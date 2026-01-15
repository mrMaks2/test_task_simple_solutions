from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from .config import settings
from .database import create_tables
from .api.endpoints import router as api_router

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan контекстный менеджер для управления событиями жизненного цикла"""
    # Startup
    try:
        await create_tables()
        logging.info("Database tables created successfully")
    except Exception as e:
        logging.error(f"Error creating tables: {e}")
        raise
    
    yield
    
    # Shutdown
    from .database import engine
    try:
        await engine.dispose()
        logging.info("Database connections closed")
    except Exception as e:
        logging.error(f"Error closing database connections: {e}")


app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Включаем роутер
app.include_router(api_router, prefix="/api/v1", tags=["ticker"])


@app.get("/")
async def root():
    """Корневой эндпоинт с информацией об API"""
    return {
        "message": settings.API_TITLE,
        "version": settings.API_VERSION,
        "database": "SQLite" if settings.is_sqlite else "PostgreSQL",
        "environment": settings.ENVIRONMENT,
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "ticker_history": "/api/v1/ticker/{ticker}/history",
            "latest_price": "/api/v1/ticker/{ticker}/latest",
            "filter_by_date": "/api/v1/ticker/{ticker}/filter",
            "available_tickers": "/api/v1/tickers",
        }
    }


@app.get("/health")
async def health_check():
    """Проверка здоровья приложения"""
    from .database import engine
    try:
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    return {
        "status": "ok" if db_status == "healthy" else "error",
        "database": db_status,
        "environment": settings.ENVIRONMENT,
        "debug_mode": settings.DEBUG,
    }