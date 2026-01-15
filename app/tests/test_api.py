import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from ..main import app
from ..database import Base, get_db
from ..models import TickerData
from ..crud import crud

# Тестовая асинхронная БД (SQLite in-memory)
SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db() -> AsyncSession:
    """Асинхронная зависимость для тестовой БД"""
    async with TestingSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# Переопределяем зависимость в FastAPI приложении
app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Фикстура для создания и очистки тестовой БД"""
    # Создаем таблицы
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield
    
    # Удаляем таблицы после теста
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    # Закрываем соединения
    await engine.dispose()


@pytest_asyncio.fixture
async def test_client():
    """Фикстура для асинхронного тестового клиента"""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


@pytest.mark.asyncio
async def test_root_endpoint(test_client: AsyncClient):
    """Тест корневого эндпоинта"""
    response = await test_client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "Deribit Ticker API" in data["message"]


@pytest.mark.asyncio
async def test_health_check(test_client: AsyncClient):
    """Тест health check эндпоинта"""
    response = await test_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data


@pytest.mark.asyncio
async def test_get_available_tickers_empty(test_client: AsyncClient):
    """Тест получения пустого списка тикеров"""
    response = await test_client.get("/api/v1/tickers")
    assert response.status_code == 200
    data = response.json()
    assert "tickers" in data
    assert data["tickers"] == []


@pytest.mark.asyncio
async def test_get_ticker_history_empty(test_client: AsyncClient):
    """Тест получения истории пустого тикера"""
    response = await test_client.get("/api/v1/ticker/BTC-USD/history")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "count" in data
    assert data["count"] == 0
    assert len(data["data"]) == 0


@pytest.mark.asyncio
async def test_get_latest_price_not_found(test_client: AsyncClient):
    """Тест получения последней цены несуществующего тикера"""
    response = await test_client.get("/api/v1/ticker/BTC-USD/latest")
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
    assert "No data found" in data["detail"]


@pytest.mark.asyncio
async def test_filter_by_date_empty(test_client: AsyncClient):
    """Тест фильтрации по дате пустых данных"""
    response = await test_client.get("/api/v1/ticker/BTC-USD/filter")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 0


@pytest.mark.asyncio
async def test_create_and_retrieve_ticker(test_client: AsyncClient):
    """Тест создания и получения данных тикера"""
    # Создаем тестовые данные через API
    async with TestingSessionLocal() as session:
        # Создаем тестовые записи
        from datetime import datetime
        from ..schemas import TickerDataCreate
        
        # Создаем несколько записей
        ticker_data_list = [
            TickerDataCreate(
                ticker="BTC-USD",
                price=45000.50,
                timestamp=int(datetime.now().timestamp())
            ),
            TickerDataCreate(
                ticker="BTC-USD",
                price=45100.75,
                timestamp=int(datetime.now().timestamp()) + 60
            ),
            TickerDataCreate(
                ticker="ETH-USD",
                price=2500.25,
                timestamp=int(datetime.now().timestamp())
            ),
        ]
        
        for data in ticker_data_list:
            await crud.create_ticker_data(session, data)
        
        await session.commit()
    
    # Тестируем получение истории BTC-USD
    response = await test_client.get("/api/v1/ticker/BTC-USD/history")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 2
    
    # Тестируем последнюю цену BTC-USD
    response = await test_client.get("/api/v1/ticker/BTC-USD/latest")
    assert response.status_code == 200
    latest_data = response.json()
    assert latest_data["ticker"] == "BTC-USD"
    assert latest_data["price"] == 45100.75
    
    # Тестируем фильтрацию по дате
    start_time = int(datetime.now().timestamp()) - 100
    end_time = int(datetime.now().timestamp()) + 100
    
    response = await test_client.get(
        f"/api/v1/ticker/BTC-USD/filter",
        params={"start_date": start_time, "end_date": end_time}
    )
    assert response.status_code == 200
    filtered_data = response.json()
    assert filtered_data["count"] == 2
    
    # Тестируем получение списка тикеров
    response = await test_client.get("/api/v1/tickers")
    assert response.status_code == 200
    tickers_data = response.json()
    assert "tickers" in tickers_data
    assert set(tickers_data["tickers"]) == {"BTC-USD", "ETH-USD"}


@pytest.mark.asyncio
async def test_invalid_ticker_format(test_client: AsyncClient):
    """Тест обработки некорректного формата тикера"""
    response = await test_client.get("/api/v1/ticker/INVALID-TICKER/history")
    # Может возвращать 200 с пустыми данными или 400 с ошибкой валидации
    assert response.status_code in [200, 400]


@pytest.mark.asyncio
async def test_pagination(test_client: AsyncClient):
    """Тест пагинации"""
    # Создаем 15 тестовых записей
    async with TestingSessionLocal() as session:
        from datetime import datetime
        from ..schemas import TickerDataCreate
        
        for i in range(15):
            ticker_data = TickerDataCreate(
                ticker="BTC-USD",
                price=45000 + i,
                timestamp=int(datetime.now().timestamp()) + i
            )
            await crud.create_ticker_data(session, ticker_data)
        
        await session.commit()
    
    # Тест лимита
    response = await test_client.get("/api/v1/ticker/BTC-USD/history?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 5
    assert len(data["data"]) == 5
    
    # Тест skip
    response = await test_client.get("/api/v1/ticker/BTC-USD/history?skip=10")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 5  # Осталось 5 записей после skip 10


@pytest.mark.asyncio
async def test_ticker_stats(test_client: AsyncClient):
    """Тест получения статистики"""
    async with TestingSessionLocal() as session:
        from datetime import datetime
        from ..schemas import TickerDataCreate
        
        # Создаем тестовые данные с разными ценами
        prices = [100.0, 200.0, 300.0, 400.0, 500.0]
        for i, price in enumerate(prices):
            ticker_data = TickerDataCreate(
                ticker="BTC-USD",
                price=price,
                timestamp=int(datetime.now().timestamp()) + i
            )
            await crud.create_ticker_data(session, ticker_data)
        
        await session.commit()
    
    response = await test_client.get("/api/v1/ticker/BTC-USD/stats")
    assert response.status_code == 200
    data = response.json()
    
    assert "ticker" in data
    assert "stats" in data
    assert data["ticker"] == "BTC-USD"
    assert data["stats"]["count"] == 5
    assert data["stats"]["min_price"] == 100.0
    assert data["stats"]["max_price"] == 500.0
    assert data["stats"]["avg_price"] == 300.0