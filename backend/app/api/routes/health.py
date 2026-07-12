from fastapi import APIRouter, Request

from app.schemas.common import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    supabase_client = request.app.state.supabase_client
    db_connected = await supabase_client.health_check()
    return HealthResponse(
        status="ok" if db_connected else "degraded",
        database_connected=db_connected,
        openai_configured=bool(settings.openai_api_key),
    )
