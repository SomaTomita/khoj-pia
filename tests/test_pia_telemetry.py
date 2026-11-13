"""Privacy tests for Khoj's usage telemetry (Issue 3). Each names the GDPR provision it relates to.

  identifiers  The outgoing record does not carry the account UUID or a conversation ID
               GDPR Art. 4(1) and Recital 30 (online identifiers are personal data); Art. 4(5) and
               Recital 26 (pseudonymised data stays personal data); Art. 5(1)(c) minimisation
  shared view  Opening a shared chat does not put its topic into telemetry
               GDPR Art. 9(1) (health data); Art. 5(1)(b) and (c) purpose limitation, minimisation

The upload call is mocked, so nothing is sent. Each test first checks that an upload attempt happened.
"""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import UUID

import pytest
from fastapi import FastAPI, Request
from starlette.authentication import AuthCredentials

from khoj import configure
from khoj.configure import AuthenticatedKhojUser, upload_telemetry
from khoj.database.adapters import ConversationAdapters, PublicConversationAdapters
from khoj.database.models import ChatMessageModel
from khoj.routers.api_chat import get_shared_chat
from khoj.routers.helpers import CommonQueryParamsClass, update_telemetry_state
from khoj.utils import constants, state
from tests.helpers import UserFactory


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
