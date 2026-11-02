import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from asgiref.sync import sync_to_async

from khoj.database.models import Conversation, UserMemory
from khoj.processor.conversation.utils import message_to_log, save_to_conversation_log
from khoj.routers.helpers import (
    MemoryUpdates,
    ai_update_memories,
    extract_facts_from_query,
)
from tests.helpers import UserFactory, acreate_test_memory

# Synthetic private data. Markers and fragments must never appear in the log file.
QUESTION_MARKER = "PIA-Q-7f3a"
QUESTION_FRAGMENT = "HIV test came back positive"
PRIVATE_QUESTION = f"{QUESTION_MARKER} my {QUESTION_FRAGMENT}, who should I tell?"

ANSWER_MARKER = "PIA-A-91c2"
ANSWER_FRAGMENT = "not required to tell your employer"
PRIVATE_ANSWER = f"{ANSWER_MARKER} you are {ANSWER_FRAGMENT}."

PRIVATE_USERNAME = "pia-user-4d8e"

FACT_MARKER = "PIA-FACT-c0de"
FACT_FRAGMENT = "I am HIV positive"
PRIVATE_FACT = f"{FACT_MARKER} {FACT_FRAGMENT}"


@pytest.fixture
def khoj_log_file(tmp_path):
    """Attach a DEBUG file handler to the khoj logger, mirroring main.py."""
    log_path = tmp_path / "khoj.log"  # Operational log file
    khoj_logger = logging.getLogger("khoj")
    previous_level = khoj_logger.level
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setLevel(logging.DEBUG)
    khoj_logger.addHandler(handler)
    khoj_logger.setLevel(logging.DEBUG)
    try:
        yield log_path
    finally:
        handler.flush()
        khoj_logger.removeHandler(handler)
        handler.close()
        khoj_logger.setLevel(previous_level)


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_conversation_turn_is_saved_but_not_written_to_log_file(khoj_log_file):
    # Arrange
    user = await sync_to_async(UserFactory)(username=PRIVATE_USERNAME)

    # Act
    with patch("khoj.routers.helpers.ai_update_memories", new=AsyncMock()) as update_memories:
        await save_to_conversation_log(
            q=PRIVATE_QUESTION,
            chat_response=PRIVATE_ANSWER,
            user=user,
            tracer={},
        )

    # Assert
    conversation = await Conversation.objects.filter(user=user).afirst()
    assert conversation is not None
    # DB conversation history
    stored_messages = [message["message"] for message in conversation.conversation_log["chat"]]
    assert PRIVATE_QUESTION in stored_messages
    assert PRIVATE_ANSWER in stored_messages
    update_memories.assert_awaited_once()
    history = update_memories.await_args.kwargs["conversation_history"]
    assert [message.message for message in history] == [PRIVATE_QUESTION, PRIVATE_ANSWER]

    # Operational log
    log_text = khoj_log_file.read_text(encoding="utf-8")
    assert QUESTION_MARKER not in log_text
    assert QUESTION_FRAGMENT not in log_text
    assert ANSWER_MARKER not in log_text
    assert ANSWER_FRAGMENT not in log_text
    assert PRIVATE_USERNAME not in log_text


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_deleted_memory_text_does_not_remain_in_log_file(khoj_log_file):
    # Arrange
    user = await sync_to_async(UserFactory)(username=PRIVATE_USERNAME)

    async def save_without_embedding_model(user, memory, agent=None):
        # save_memory needs the embedding model; store the same row with dummy embeddings instead
        return await acreate_test_memory(user, agent=agent, raw_text=memory)

    # Act
    with (
        patch("khoj.routers.helpers.ConversationAdapters.ais_memory_enabled", new=AsyncMock(return_value=True)),
        patch("khoj.routers.helpers.extract_facts_from_query", new=AsyncMock()) as extract_facts,
        patch(
            "khoj.routers.helpers.UserMemoryAdapters.save_memory",
            new=AsyncMock(side_effect=save_without_embedding_model),
        ) as save_memory,
    ):
        extract_facts.return_value = MemoryUpdates(create=[PRIVATE_FACT], delete=[])
        await ai_update_memories(user=user, conversation_history=[], memories=[], agent=None)
        memory = await UserMemory.objects.aget(user=user)

        extract_facts.return_value = MemoryUpdates(create=[], delete=[str(memory.id)])
        await ai_update_memories(user=user, conversation_history=[], memories=[memory], agent=None)

    # Assert
    save_memory.assert_awaited_once_with(user, PRIVATE_FACT, agent=None)
    assert memory.raw == PRIVATE_FACT
    assert not await UserMemory.objects.filter(user=user).aexists()

    # Operational log
    log_text = khoj_log_file.read_text(encoding="utf-8")
    assert FACT_MARKER not in log_text
    assert FACT_FRAGMENT not in log_text


# ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "reply_text",
    [
        pytest.param('{"create": ["' + PRIVATE_FACT + '"], "delete": ', id="invalid-json"),
        # Valid JSON with the wrong type: the validation error repeats the input
        pytest.param('{"create": "' + PRIVATE_FACT + '", "delete": []}', id="wrong-type"),
    ],
)
@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_malformed_fact_extraction_response_is_not_written_to_log_file(khoj_log_file, reply_text):
    # Arrange
    user = await sync_to_async(UserFactory)(username=PRIVATE_USERNAME)
    malformed_response = SimpleNamespace(text=reply_text)
    agent = MagicMock(chat_model=None)

    # Act
    with patch(
        "khoj.routers.helpers.send_message_to_model_wrapper", new=AsyncMock(return_value=malformed_response)
    ) as send_to_model:
        result = await extract_facts_from_query(user=user, conversation_history=[], agent=agent)

    # Assert
    # Invalid replies return an empty update without logging private text.
    send_to_model.assert_awaited_once()
    assert result == MemoryUpdates(create=[], delete=[])

    # Operational log
    log_text = khoj_log_file.read_text(encoding="utf-8")
    assert FACT_MARKER not in log_text
    assert FACT_FRAGMENT not in log_text


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_valid_fact_extraction_response_is_parsed(khoj_log_file):
    """A privacy fix must preserve fact extraction from valid model replies."""
    # Arrange
    user = await sync_to_async(UserFactory)(username=PRIVATE_USERNAME)
    valid_response = SimpleNamespace(text='{"create": ["' + PRIVATE_FACT + '"], "delete": ["42"]}')
    agent = MagicMock(chat_model=None)

    # Act
    with patch(
        "khoj.routers.helpers.send_message_to_model_wrapper", new=AsyncMock(return_value=valid_response)
    ) as send_to_model:
        result = await extract_facts_from_query(user=user, conversation_history=[], agent=agent)

    # Assert
    send_to_model.assert_awaited_once()
    assert result == MemoryUpdates(create=[PRIVATE_FACT], delete=["42"])
    # Operational log
    log_text = khoj_log_file.read_text(encoding="utf-8")
    assert FACT_MARKER not in log_text
    assert FACT_FRAGMENT not in log_text


# ----------------------------------------------------------------------------------------------------
def test_chat_message_validation_error_is_not_written_to_log_file(khoj_log_file):
    # Arrange
    # Validation errors can repeat the private value of an unexpected field.
    unexpected_metadata = {"unexpectedField": PRIVATE_FACT}

    # Act
    # Pass a fresh history to avoid the function's mutable default.
    messages = message_to_log(
        user_message=PRIVATE_QUESTION,
        chat_response=PRIVATE_ANSWER,
        user_message_metadata=unexpected_metadata,
        khoj_message_metadata=unexpected_metadata,
        chat_history=[],
    )

    # Assert
    assert [message.message for message in messages] == [PRIVATE_QUESTION, PRIVATE_ANSWER]

    # Operational log
    log_text = khoj_log_file.read_text(encoding="utf-8")
    assert QUESTION_MARKER not in log_text
    assert QUESTION_FRAGMENT not in log_text
    assert ANSWER_MARKER not in log_text
    assert ANSWER_FRAGMENT not in log_text
    assert FACT_MARKER not in log_text
    assert FACT_FRAGMENT not in log_text


# ----------------------------------------------------------------------------------------------------
@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_failed_chat_history_construction_is_not_written_to_log_file(khoj_log_file):
    # Arrange
    # A reference without the required "file" field prevents message construction.
    user = await sync_to_async(UserFactory)(username=PRIVATE_USERNAME)
    broken_reference = {"compiled": PRIVATE_FACT}

    # Act
    with patch("khoj.routers.helpers.ai_update_memories", new=AsyncMock()):
        await save_to_conversation_log(
            q=PRIVATE_QUESTION,
            chat_response=PRIVATE_ANSWER,
            user=user,
            compiled_references=[broken_reference],
            tracer={},
        )

    # Assert
    assert not await Conversation.objects.filter(user=user).aexists()

    # Operational log
    log_text = khoj_log_file.read_text(encoding="utf-8")
    assert QUESTION_MARKER not in log_text
    assert QUESTION_FRAGMENT not in log_text
    assert ANSWER_MARKER not in log_text
    assert ANSWER_FRAGMENT not in log_text
    assert FACT_MARKER not in log_text
    assert FACT_FRAGMENT not in log_text
