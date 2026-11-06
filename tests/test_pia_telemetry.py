import asyncio
import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import UUID

import pytest
from fastapi import FastAPI, Request
from starlette.authentication import AuthCredentials

from khoj import configure
from khoj.configure import AuthenticatedKhojUser, upload_telemetry
from khoj.database.adapters import ConversationAdapters, PublicConversationAdapters
from khoj.database.models import ChatMessageModel, Conversation
from khoj.routers.api_chat import fork_public_conversation, get_shared_chat
from khoj.routers.api_phone import update_phone_number
from khoj.routers.helpers import CommonQueryParamsClass, update_telemetry_state
from khoj.utils import constants, state
from tests.helpers import UserFactory


@pytest.mark.parametrize("disabled", [False, True])
def test_telemetry_upload_respects_disable_setting(monkeypatch, disabled):
    # Supply one synthetic queued event.
    event = {"telemetry_type": "api", "api": "privacy_test"}
    monkeypatch.setattr(state, "telemetry", [event])
    monkeypatch.setattr(state, "telemetry_disabled", disabled)

    # Record calls without sending anything over the network.
    mock_post = Mock()
    monkeypatch.setattr(configure.requests, "post", mock_post)

    configure.upload_telemetry()

    if disabled:
        mock_post.assert_not_called()
    else:
        mock_post.assert_called_once_with(
            configure.constants.telemetry_server,
            json=[event],
        )


@pytest.mark.parametrize(
    "identifier",
    ["user_uuid", "conversation_id"],
)
def test_outgoing_telemetry_excludes_identifiers(monkeypatch, identifier):
    # Synthetic identifiers: no real user or conversation data.
    user_uuid = "11111111-1111-4111-8111-111111111111"
    conversation_id = "22222222-2222-4222-8222-222222222222"

    user = SimpleNamespace(uuid=UUID(user_uuid))
    request = SimpleNamespace(
        user=SimpleNamespace(
            is_authenticated=True,
            object=user,
            client_app=None,
        )
    )

    # Start with an empty queue and enable telemetry in this test only.
    monkeypatch.setattr(state, "telemetry", [])
    monkeypatch.setattr(state, "telemetry_disabled", False)

    # Intercept the outgoing request.
    mock_post = Mock()
    monkeypatch.setattr(configure.requests, "post", mock_post)

    # Exercise the real collection and record-building functions.
    update_telemetry_state(
        request=request,
        telemetry_type="api",
        api="chat_sessions",
        client="web",
        user_agent="privacy-test",
        host="localhost:42110",
        referer=(f"http://localhost:42110/chat?conversationId={conversation_id}"),
    )

    # Exercise the real uploader.
    configure.upload_telemetry()

    # Ensure an upload attempt occurred before inspecting its payload.
    mock_post.assert_called_once()
    payload = json.dumps(mock_post.call_args.kwargs["json"])

    forbidden_value = {
        "user_uuid": user_uuid,
        "conversation_id": conversation_id,
    }[identifier]

    assert forbidden_value not in payload, f"Privacy violation: {identifier} appears in outgoing telemetry"


PRIVATE_MARKER = "pia-health-42"
PRIVATE_FRAGMENT = "type 2 diabetes"
PRIVATE_QUESTION = f"{PRIVATE_MARKER} I have {PRIVATE_FRAGMENT}"
PRIVATE_ANSWER = "Please discuss your questions with your clinician."
TEST_PHONE_NUMBER = "+447700900123"  # Synthetic number; messaging is mocked.


@pytest.fixture
def shared_conversation():
    owner = UserFactory()
    messages = [
        ChatMessageModel(by="you", message=PRIVATE_QUESTION),
        ChatMessageModel(by="khoj", message=PRIVATE_ANSWER),
    ]
    conversation = asyncio.run(
        ConversationAdapters.save_conversation(
            user=owner,
            new_messages=messages,
            user_message=PRIVATE_QUESTION,
        )
    )
    # Generate the public slug through the real DB adapter and model signal.
    return ConversationAdapters.make_public_conversation_copy(conversation)


@pytest.fixture
def telemetry_request(default_user):
    app = FastAPI()
    app.add_api_route("/chat", lambda: None, name="chat_page")
    return Request(
        {
            "type": "http",
            "app": app,
            "user": AuthenticatedKhojUser(default_user),
            "auth": AuthCredentials(["authenticated"]),
        }
    )


@pytest.fixture
def telemetry_sender(monkeypatch):
    monkeypatch.setattr(state, "telemetry", [])
    monkeypatch.setattr(state, "telemetry_disabled", False)
    # Avoid reading or creating the installation ID file, including in future fixes.
    monkeypatch.setattr("khoj.utils.helpers.get_server_id", lambda: "pia-test-installation")
    # Keep collection and upload real; stop the request at the network boundary.
    with patch("khoj.configure.requests.post") as sender:
        yield sender


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
def test_forked_chat_content_is_not_sent_in_telemetry(shared_conversation, telemetry_request, telemetry_sender):
    # Arrange
    common = CommonQueryParamsClass(
        client="web",
        user_agent="pia-test-browser",
        referer="http://localhost:42110/chat",
        host="localhost:42110",
    )

    # Act
    response = fork_public_conversation(
        request=telemetry_request,
        common=common,
        public_conversation_slug=shared_conversation.slug,
    )
    upload_telemetry()

    # Assert
    assert response.status_code == 200
    conversation_id = json.loads(response.body)["conversation_id"]
    # DB: the shared messages are still copied to the requesting user's conversation.
    conversation = Conversation.objects.get(id=conversation_id, user=telemetry_request.user.object)
    assert conversation.conversation_log == shared_conversation.conversation_log
    assert [message["message"] for message in conversation.conversation_log["chat"]] == [
        PRIVATE_QUESTION,
        PRIVATE_ANSWER,
    ]

    telemetry_sender.assert_called_once()
    assert telemetry_sender.call_args.args == (constants.telemetry_server,)
    payload = telemetry_sender.call_args.kwargs["json"]
    assert len(payload) == 1
    assert payload[0]["api"] == "fork_public_conversation"
    assert state.telemetry == []

    # Outgoing telemetry: the public slug must not disclose words from the question.
    sent_text = json.dumps(payload).lower()
    assert PRIVATE_MARKER not in sent_text
    assert PRIVATE_FRAGMENT not in sent_text
    assert PRIVATE_FRAGMENT.replace(" ", "-") not in sent_text


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
def test_phone_registration_does_not_identify_previous_telemetry(telemetry_request, telemetry_sender):
    """Phone-enabled backend scenario; the default local setup need not expose this API."""
    # Arrange: earlier usage has already reached the simulated telemetry receiver.
    for api in ("chat_sessions", "chat_options"):
        update_telemetry_state(
            request=telemetry_request,
            telemetry_type="api",
            api=api,
            client="web",
            user_agent="pia-test-browser",
            referer="http://localhost:42110/chat",
            host="localhost:42110",
        )
    upload_telemetry()
    telemetry_sender.assert_called_once()
    earlier_events = deepcopy(telemetry_sender.call_args.kwargs["json"])
    assert [event["api"] for event in earlier_events] == ["chat_sessions", "chat_options"]
    assert TEST_PHONE_NUMBER not in json.dumps(earlier_events)

    # Act: use real phone registration and DB saving, but never send an OTP or WhatsApp message.
    with patch("khoj.routers.api_phone.create_otp", return_value=True) as send_otp:
        response = asyncio.run(
            update_phone_number(
                request=telemetry_request,
                phone_number=TEST_PHONE_NUMBER,
                client="web",
                rate_limiter_per_day=None,
            )
        )
        upload_telemetry()

    # Assert: registration still works and its usage event is still sent.
    assert response == {"status": "ok"}
    user = telemetry_request.user.object
    user.refresh_from_db()
    assert str(user.phone_number) == TEST_PHONE_NUMBER
    assert not user.verified_phone_number  # Registration is not proof of number ownership.
    send_otp.assert_called_once_with(user)
    assert telemetry_sender.call_count == 2
    assert all(call.args == (constants.telemetry_server,) for call in telemetry_sender.call_args_list)
    registration_events = deepcopy(telemetry_sender.call_args.kwargs["json"])
    assert len(registration_events) == 1
    assert registration_events[0]["api"] == "set_phone_number"
    assert state.telemetry == []

    # Simulate joining received events by ID, without using the local user database.
    phone_linked_ids = {
        event["server_id"]
        for event in registration_events
        if TEST_PHONE_NUMBER in json.dumps(event) and event.get("server_id")
    }
    linked_earlier_events = [event["api"] for event in earlier_events if event.get("server_id") in phone_linked_ids]
    assert not linked_earlier_events, (
        f"Phone registration links the submitted number to earlier telemetry: {linked_earlier_events}"
    )
    assert TEST_PHONE_NUMBER not in json.dumps(registration_events)


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
def test_shared_chat_url_content_is_not_sent_in_telemetry(shared_conversation, telemetry_request, telemetry_sender):
    # Arrange
    shared_path = PublicConversationAdapters.get_public_conversation_url(shared_conversation)
    common = CommonQueryParamsClass(
        client="web",
        user_agent="pia-test-browser",
        referer=f"http://localhost:42110{shared_path}",
        host="localhost:42110",
    )

    # Act
    response = get_shared_chat(
        request=telemetry_request,
        common=common,
        public_conversation_slug=shared_conversation.slug,
    )
    upload_telemetry()

    # Assert
    assert response["status"] == "ok"
    assert [message["message"] for message in response["response"]["chat"]] == [
        PRIVATE_QUESTION,
        PRIVATE_ANSWER,
    ]

    telemetry_sender.assert_called_once()
    assert telemetry_sender.call_args.args == (constants.telemetry_server,)
    payload = telemetry_sender.call_args.kwargs["json"]
    assert len(payload) == 1
    assert payload[0]["api"] == "get_shared_chat_history"
    assert state.telemetry == []

    # Outgoing telemetry: the referrer must not disclose words from the question.
    sent_text = json.dumps(payload).lower()
    assert PRIVATE_MARKER not in sent_text
    assert PRIVATE_FRAGMENT not in sent_text
    assert PRIVATE_FRAGMENT.replace(" ", "-") not in sent_text
