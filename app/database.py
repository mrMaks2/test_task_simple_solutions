from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import declarative_base
import logging
from typing import AsyncGenerator

from .config import settings

# Настройка логгера
logger = logging.getLogger(__name__)

# Создаем асинхронный движок
engine: AsyncEngine = create_async_engine(
    settings.async_database_url,
    echo=False,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,
)

# Создаем фабрику асинхронных сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Асинхронная зависимость для получения сессии БД.
    Используется в FastAPI зависимостях.
    """
    async with AsyncSessionLocal() as session:
        try:
            logger.debug("Сессия БД открыта")
            yield session
        except Exception as e:
            logger.error(f"Ошибка сессии БД: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()
            logger.debug("Сессия БД закрыта")


async def create_tables() -> None:
    """Создание таблиц в базе данных (асинхронно)"""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Успешное создание таблицы в БД")
    except Exception as e:
        logger.error(f"Ошибка создания таблицы в БД: {e}")
        raise


async def drop_tables() -> None:
    """Удаление всех таблиц (асинхронно)"""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        logger.info("Успешное удаление таблисы с БД")
    except Exception as e:
        logger.error(f"Ошибка удаления таблицы с БД: {e}")
        raise


async def close_db() -> None:
    """Закрытие всех соединений с базой данных"""
    try:
        await engine.dispose()
        logger.info("Подключения к БД успешно закрыты")
    except Exception as e:
        logger.error(f"Ошибка закрытия соединения с БД: {e}")