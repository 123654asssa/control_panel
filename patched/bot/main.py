"""Telegram bot entry point.

Designed to be crash-resistant:
- Uses MemoryStorage as fallback if Redis is unavailable.
- Top-level asyncio exception handler prevents bot from crashing on unexpected input.
- Startup fails loudly if BOT_TOKEN is not set (do not swallow that error).
"""
import asyncio
import logging
import sys

from services.django_setup import setup_django

setup_django()

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
try:
    from aiogram.fsm.storage.redis import RedisStorage
except Exception:
    RedisStorage = None

from bot_config import BOT_TOKEN, REDIS_URL
from handlers.start import router as start_router
from handlers.stock_forms import router as stock_forms_router
from handlers.finance_sales_forms import router as finance_sales_router
from handlers.menu import router as menu_router

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s %(name)s: %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def build_storage():
    """Try Redis first; fall back to MemoryStorage if unavailable."""
    if REDIS_URL and RedisStorage:
        try:
            storage = RedisStorage.from_url(REDIS_URL)
            logger.info('Bot FSM storage: Redis (%s)', REDIS_URL)
            return storage
        except Exception as exc:
            logger.warning('RedisStorage unavailable (%s), using MemoryStorage.', exc)
    logger.info('Bot FSM storage: MemoryStorage (in-process)')
    return MemoryStorage()


async def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            'TELEGRAM_BOT_TOKEN is not set. Add it to backend/.env and restart the bot.'
        )
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=build_storage())

    # FSM form handlers must be registered BEFORE the general menu handler.
    dp.include_router(start_router)
    dp.include_router(stock_forms_router)
    dp.include_router(finance_sales_router)
    dp.include_router(menu_router)

    logger.info('Bot polling started.')
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logger.info('Bot stopped.')


def _handle_exception(loop, context):
    """Prevent the event loop from crashing on unhandled exceptions in tasks."""
    exc = context.get('exception')
    msg = context.get('message', '')
    if exc:
        logger.error('Unhandled bot exception: %s — %s', type(exc).__name__, exc)
    else:
        logger.error('Unhandled bot loop error: %s', msg)


if __name__ == '__main__':
    loop = asyncio.new_event_loop()
    loop.set_exception_handler(_handle_exception)
    try:
        loop.run_until_complete(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info('Bot shutdown requested.')
    except Exception as exc:
        logger.critical('Fatal bot startup error: %s', exc, exc_info=True)
        sys.exit(1)
    finally:
        loop.close()
