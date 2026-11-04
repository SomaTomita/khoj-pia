import pytest
import json

from unittest.mock import Mock

from types import SimpleNamespace

from uuid import UUID

from khoj import configure
from khoj.utils import state
from khoj.routers.helpers import update_telemetry_state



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
        referer=(
            "http://localhost:42110/chat"
            f"?conversationId={conversation_id}"
        ),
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

    assert forbidden_value not in payload, (
        f"Privacy violation: {identifier} appears in outgoing telemetry"
    )