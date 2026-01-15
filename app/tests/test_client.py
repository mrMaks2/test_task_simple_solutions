import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import datetime
import aiohttp

from ..deribit_client import DeribitClient


@pytest.mark.asyncio
async def test_deribit_client_creation():
    """Тест создания клиента"""
    client = DeribitClient()
    assert client.base_url == "https://www.deribit.com/api/v2"
    assert client.session is None
    
    client = DeribitClient(base_url="https://test.com/api/v2")
    assert client.base_url == "https://test.com/api/v2"


@pytest.mark.asyncio
async def test_get_index_price_success():
    """Тест успешного получения цены индекса"""
    client = DeribitClient()
    
    # Мокаем _make_request напрямую
    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "result": {"index_price": 45000.50}
        }
        
        fixed_time = datetime.datetime(2024, 1, 1, 12, 0, 0)
        with patch('app.deribit_client.datetime') as mock_datetime:
            mock_datetime.now.return_value = fixed_time
            
            result = await client.get_index_price("btc_usd")
            
            assert result is not None
            assert result["ticker"] == "BTC_USD"
            assert result["price"] == 45000.50
            assert result["timestamp"] == int(fixed_time.timestamp())


@pytest.mark.asyncio
async def test_get_index_price_invalid_response():
    """Тест обработки некорректного ответа"""
    client = DeribitClient()
    
    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            "error": {"code": 10001, "message": "Invalid params"}
        }
        
        result = await client.get_index_price("btc_usd")
        assert result is None


@pytest.mark.asyncio
async def test_get_index_price_network_error():
    """Тест обработки сетевой ошибки"""
    client = DeribitClient()
    
    with patch.object(client, '_make_request') as mock_request:
        mock_request.side_effect = aiohttp.ClientError("Network error")
        
        result = await client.get_index_price("btc_usd")
        assert result is None


@pytest.mark.asyncio
async def test_get_btc_usd_price():
    """Тест получения цены BTC-USD"""
    client = DeribitClient()
    
    with patch.object(client, 'get_index_price') as mock_get_price:
        mock_get_price.return_value = {
            "ticker": "BTC_USD",
            "price": 45000.50,
            "timestamp": 1234567890
        }
        
        result = await client.get_btc_usd_price()
        assert result is not None
        assert result["ticker"] == "BTC_USD"
        assert result["price"] == 45000.50


@pytest.mark.asyncio
async def test_get_eth_usd_price():
    """Тест получения цены ETH-USD"""
    client = DeribitClient()
    
    with patch.object(client, 'get_index_price') as mock_get_price:
        mock_get_price.return_value = {
            "ticker": "ETH_USD",
            "price": 2500.75,
            "timestamp": 1234567890
        }
        
        result = await client.get_eth_usd_price()
        assert result is not None
        assert result["ticker"] == "ETH_USD"
        assert result["price"] == 2500.75


@pytest.mark.asyncio
async def test_get_all_prices():
    """Тест получения всех цен"""
    client = DeribitClient()
    
    with patch.object(client, 'get_btc_usd_price') as mock_btc:
        with patch.object(client, 'get_eth_usd_price') as mock_eth:
            mock_btc.return_value = {
                "ticker": "BTC_USD",
                "price": 45000.50,
                "timestamp": 1234567890
            }
            mock_eth.return_value = {
                "ticker": "ETH_USD",
                "price": 2500.75,
                "timestamp": 1234567890
            }
            
            results = await client.get_all_prices()
            
            assert "BTC-USD" in results
            assert "ETH-USD" in results
            assert results["BTC-USD"]["price"] == 45000.50
            assert results["ETH-USD"]["price"] == 2500.75


@pytest.mark.asyncio
async def test_get_all_prices_with_error():
    """Тест получения всех цен с ошибкой в одном запросе"""
    client = DeribitClient()
    
    with patch.object(client, 'get_btc_usd_price') as mock_btc:
        with patch.object(client, 'get_eth_usd_price') as mock_eth:
            mock_btc.return_value = {
                "ticker": "BTC_USD",
                "price": 45000.50,
                "timestamp": 1234567890
            }
            mock_eth.return_value = None  # Ошибка при получении ETH
            
            results = await client.get_all_prices()
            
            assert "BTC-USD" in results
            assert "ETH-USD" in results
            assert results["BTC-USD"] is not None
            assert results["ETH-USD"] is None


@pytest.mark.asyncio
async def test_client_context_manager():
    """Тест работы контекстного менеджера"""
    with patch('aiohttp.ClientSession') as mock_session_class:
        mock_session = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock()
        mock_session_class.return_value = mock_session
        
        async with DeribitClient() as client:
            assert client.session is mock_session


@pytest.mark.asyncio
async def test_custom_base_url():
    """Тест работы с кастомным базовым URL"""
    custom_url = "https://test.deribit.com/api/v2"
    
    client = DeribitClient(base_url=custom_url)
    assert client.base_url == custom_url
    
    # Проверяем, что URL используется в _make_request
    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {"result": {"index_price": 45000.50}}
        
        await client.get_index_price("btc_usd")
        
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        method, endpoint = args[0], args[1]
        
        assert method == "GET"
        assert endpoint == "/public/get_index_price"
        assert "params" in kwargs
        assert kwargs["params"]["index_name"] == "BTCUSD"
        assert client.base_url == custom_url