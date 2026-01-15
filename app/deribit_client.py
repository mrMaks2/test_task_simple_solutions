import aiohttp
import asyncio
from datetime import datetime
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class DeribitClient:
    def __init__(self, base_url: str = "https://www.deribit.com/api/v2"):
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
            self.session = None
            
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """Асинхронный HTTP-запрос к Deribit API"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        try:
            # Упрощаем: убираем async with, используем напрямую
            response = await self.session.request(method, url, **kwargs)
            response.raise_for_status()
            data = await response.json()
            return data
        except aiohttp.ClientError as e:
            logger.error(f"Ошибка выполнения запроса: {e}")
            raise
        except Exception as e:
            logger.error(f"Непредвиденная ошибка: {e}")
            raise
            
    async def get_index_price(self, currency: str) -> Optional[Dict]:
        '''Получение цены'''
        try:
            # Перевод формата цены
            deribit_currency = currency.replace("_", "").upper()
            
            data = await self._make_request(
                "GET",
                f"/public/get_index_price",
                params={"index_name": deribit_currency}
            )
            
            if data.get("result"):
                return {
                    "ticker": currency.upper(),
                    "price": float(data["result"]["index_price"]),
                    "timestamp": int(datetime.now().timestamp())
                }
            return None
        except Exception as e:
            logger.error(f"Ошибка получения цены для {currency}: {e}")
            return None
            
    async def get_btc_usd_price(self) -> Optional[Dict]:
        """Получение BTC-USD"""
        return await self.get_index_price("btc_usd")
        
    async def get_eth_usd_price(self) -> Optional[Dict]:
        """Получение ETH-USD"""
        return await self.get_index_price("eth_usd")
        
    async def get_all_prices(self) -> Dict[str, Optional[Dict]]:
        """Одновременное получение цены BTC и ETH"""
        tasks = [
            self.get_btc_usd_price(),
            self.get_eth_usd_price()
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        prices = {}
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Ошибка при получении цены: {result}")
                prices[["BTC-USD", "ETH-USD"][i]] = None
            else:
                prices[["BTC-USD", "ETH-USD"][i]] = result
                
        return prices