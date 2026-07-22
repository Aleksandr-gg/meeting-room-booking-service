from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/health",
    summary="Проверка состояния сервиса",
    description="Возвращает статус работы приложения.",
)
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
