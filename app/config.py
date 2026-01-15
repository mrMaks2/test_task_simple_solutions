from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional
from functools import lru_cache
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Настройки базы данных
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:password@localhost:5432/ticker_db",
        description="URL подключения к базе данных"
    )
    
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="URL-адрес подключения Redis"
    )
    
    DERIBIT_BASE_URL: str = Field(
        default="https://www.deribit.com/api/v2",
        description="Базовый URL для API Deribit"
    )

    # Настройки пула соединений (только для PostgreSQL)
    DB_POOL_SIZE: int = Field(default=5, description="Размер пула соединений")
    DB_MAX_OVERFLOW: int = Field(default=10, description="Максимальный размер пула")
    DB_POOL_TIMEOUT: int = Field(default=30, description="Таймаут ожидания соединения")
    DB_POOL_RECYCLE: int = Field(default=3600, description="Время пересоздания соединения")
    
    # Настройки FastAPI
    API_HOST: str = Field(default="0.0.0.0", description="Хост для запуска API")
    API_PORT: int = Field(default=8000, description="Порт для запуска API")
    API_TITLE: str = Field(default="Deribit Ticker API", description="Название API")
    API_VERSION: str = Field(default="1.0.0", description="Версия API")
    API_DESCRIPTION: str = Field(
        default="API для получения и хранения цен криптовалют с биржи Deribit",
        description="Описание API"
    )
    
    # Настройки Celery
    FETCH_INTERVAL_SECONDS: int = Field(default=60, description="Интервал обновления данных (секунды)")
    
    # Настройки окружения
    ENVIRONMENT: str = Field(default="development", description="Окружение: development/production")
    DEBUG: bool = Field(default=False, description="Режим отладки")
    
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    @property
    def is_sqlite(self) -> bool:
        """Проверяем, используем ли мы SQLite"""
        return "sqlite" in self.DATABASE_URL.lower()
    
    @property
    def is_development(self) -> bool:
        """Проверяем, что это development окружение"""
        return self.ENVIRONMENT.lower() in ["dev", "development", "local"]

    @property
    def async_database_url(self) -> str:
        """URL для асинхронного подключения"""
        # Если это SQLite, возвращаем как есть
        if self.is_sqlite:
            return self.DATABASE_URL
        
        # Если это PostgreSQL, проверяем наличие asyncpg в URL
        url = self.DATABASE_URL
        if url.startswith("postgresql://") and "asyncpg" not in url:
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()