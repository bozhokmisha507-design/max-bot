import asyncio
import logging
import os

from aiohttp import web

from config import Config
from max_client import MaxClient

logger = logging.getLogger(__name__)


async def health_handler(request):
    return web.Response(text="OK")


async def yookassa_webhook_handler(request):
    try:
        data = await request.json()
    except Exception:
        logger.warning("Вебхук ЮKassa: невалидный JSON")
        return web.Response(status=400, text="Invalid JSON")

    logger.info("📥 Получен вебхук ЮKassa: event=%s", data.get("event"))

    client: MaxClient = request.app["client"]
    db = request.app["db"]

    # Обрабатываем в фоне, но с логированием ошибок
    async def _run():
        try:
            from handlers.payment import process_yookassa_webhook
            await process_yookassa_webhook(data, client, db)
        except Exception as e:
            logger.error(f"Ошибка обработки вебхука ЮKassa: {e}", exc_info=True)

    asyncio.create_task(_run())
    return web.Response(text="OK")


async def start_webhook_server(client: MaxClient, db):
    app = web.Application()
    app["client"] = client
    app["db"] = db
    app.router.add_get("/health", health_handler)

    # Регистрируем ОБА пути — и тот, что в ЮKassa, и старый
    app.router.add_post("/webhook", yookassa_webhook_handler)
    app.router.add_post("/yookassa-webhook", yookassa_webhook_handler)

    # Порт: приоритет у PORT от Bothost, fallback — 3000
    port_env = os.getenv("PORT")
    logger.info(
        "PORT env = %r, MAX_WEBHOOK_PORT = %r",
        port_env,
        Config.MAX_WEBHOOK_PORT,
    )
    if port_env:
        port = int(port_env)
    else:
        logger.warning(
            "Переменная PORT не задана. Использую fallback 3000. "
            "Убедитесь, что в панели Bothost в поле «Порт» указано то же число."
        )
        port = 3000

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"🌐 Веб-сервер запущен на 0.0.0.0:{port}")
    return runner