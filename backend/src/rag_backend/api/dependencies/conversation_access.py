"""Who may read, and chat in, a conversation."""

from __future__ import annotations

from typing import NoReturn

from fastapi import HTTPException, status

from rag_backend.api.constants import ERR_CONVERSATION_NOT_FOUND
from rag_backend.api.dependencies.conversation_caller import ConversationCaller
from rag_backend.domain.models import Conversation, User


def raise_conversation_not_found() -> NoReturn:
    """Raise the one 404 used for unknown AND inaccessible conversations."""
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=ERR_CONVERSATION_NOT_FOUND,
    )


def _owns_or_admin(conversation: Conversation, user: User | None) -> bool:
    if user is None:
        return False
    return user.is_admin() or str(conversation.user_id) == str(user.id)


def assert_conversation_writable(
    conversation: Conversation, caller: ConversationCaller
) -> None:
    """Allow chatting only in a conversation the caller holds.

    An anonymous conversation needs the visitor's ``anon_token`` issued for
    it; a signed-in user's conversation needs its owner or an admin. Anyone
    else gets the same 404 as an unknown id, so existence is never revealed.
    """
    if conversation.user_id is None:
        if str(conversation.id) not in caller.anon_conversation_ids:
            raise_conversation_not_found()
        return
    if not _owns_or_admin(conversation, caller.user):
        raise_conversation_not_found()


def assert_conversation_access(conversation: Conversation, user: User) -> None:
    """Require the conversation owner or an admin; anything else is a 404."""
    if conversation.user_id is None or not _owns_or_admin(conversation, user):
        raise_conversation_not_found()


__all__ = [
    "assert_conversation_access",
    "assert_conversation_writable",
    "raise_conversation_not_found",
]
