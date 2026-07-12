"""FastAPI application factory.

Startup sequence fails fast and loud if OPENAI_API_KEY or SUPABASE_DB_URL are
missing -- the app refuses to boot rather than serving requests that would
fail at request-time in a confusing way.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import chat, conversations, health
from app.clients.openai_client import OpenAIClient
from app.clients.supabase_client import SupabaseClient
from app.config import get_settings
from app.core.exceptions import AppError, MissingAPIKeyError
from app.logging_config import configure_logging, get_logger, log_with_fields
from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievalService

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)

    if not settings.openai_api_key:
        raise MissingAPIKeyError(
            "OPENAI_API_KEY is not set. The app will not start without it."
        )
    if not settings.supabase_db_url:
        raise MissingAPIKeyError(
            "SUPABASE_DB_URL is not set. The app will not start without it."
        )

    openai_client = OpenAIClient(settings)
    supabase_client = SupabaseClient(settings)
    await supabase_client.connect()

    embedding_service = EmbeddingService(openai_client)
    retrieval_service = RetrievalService(embedding_service, supabase_client, settings)
    conversation_service = ConversationService(supabase_client, settings)
    chat_service = ChatService(conversation_service, retrieval_service, openai_client)

    app.state.settings = settings
    app.state.supabase_client = supabase_client
    app.state.chat_service = chat_service
    app.state.conversation_service = conversation_service

    log_with_fields(logger, 20, "app_startup_complete", chat_model=settings.openai_chat_model)

    yield

    await supabase_client.disconnect()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Sunshine Properties AI Chatbot API", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        log_with_fields(
            logger,
            40 if exc.status_code >= 500 else 30,
            "app_error",
            path=request.url.path,
            status_code=exc.status_code,
            error_type=type(exc).__name__,
            detail=exc.detail,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": type(exc).__name__, "detail": exc.user_message},
        )

    app.include_router(health.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    app.include_router(conversations.router, prefix="/api")

    return app


app = create_app()
