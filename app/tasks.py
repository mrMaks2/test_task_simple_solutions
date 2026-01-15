from celery import Celery
import asyncio
import logging
from .config import settings
from .deribit_client import DeribitClient
from .schemas import TickerDataCreate
from .database import AsyncSessionLocal
from .crud import crud

logger = logging.getLogger(__name__)

celery_app = Celery(
    'ticker_tasks',
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    beat_schedule={
        'fetch-prices-every-minute': {
            'task': 'app.tasks.fetch_prices_task',
            'schedule': 60.0,
        },
    },
)


async def fetch_prices() -> None:
    """Асинхронная функция получения цен"""
    async with DeribitClient(settings.DERIBIT_BASE_URL) as client:
        try:
            prices = await client.get_all_prices()
        except Exception as e:
            logger.error(f"Ошибка получения цены от Deribit: {e}")
            return
        
        async with AsyncSessionLocal() as db:
            try:
                for ticker, price_data in prices.items():
                    if price_data:
                        ticker_schema = TickerDataCreate(**price_data)
                        await crud.create_ticker_data(db, ticker_schema)
                        logger.info(f"Сохранение цены для {ticker}: {price_data['price']}")
                    else:
                        logger.warning(f"Ошибка получения цены для {ticker}")
            except Exception as e:
                logger.error(f"Ошибка сохранения цены в БД: {e}")
                await db.rollback()


@celery_app.task
def fetch_prices_task():
    """Celery задача для асинхронного получения цен"""
    try:
        # Получаем существующий event loop или создаем новый
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # Запускаем асинхронную функцию
        loop.run_until_complete(fetch_prices())
    except Exception as e:
        logger.error(f"Ошибка в fetch_prices_task: {e}")
        raise


@celery_app.task
def cleanup_old_data(days_to_keep: int = 30):
    """Задача для очистки старых данных"""
    async def cleanup():
        async with AsyncSessionLocal() as db:
            deleted_count = await crud.delete_old_data(db, days_to_keep)
            logger.info(f"Удалены старые записи {deleted_count}")
    
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    loop.run_until_complete(cleanup())