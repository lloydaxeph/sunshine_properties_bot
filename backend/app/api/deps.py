"""FastAPI dependency providers.

Services are constructed once at app startup and stashed on `app.state`
(see main.py); these Depends functions just pull them back out per-request.
"""
from fastapi import Request

from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


def get_conversation_service(request: Request) -> ConversationService:
    return request.app.state.conversation_service
