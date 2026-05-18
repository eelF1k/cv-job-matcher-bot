from fastapi import APIRouter, Request

router = APIRouter()


@router.post("/telegram")
async def telegram_webhook(request: Request) -> dict[str, str]:
    """Webhook endpoint for aiogram (week 2+)."""
    _ = await request.json()
    return {"ok": "true"}
