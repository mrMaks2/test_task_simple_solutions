from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional, Sequence
from datetime import datetime

from . import models, schemas


class AsyncCRUD:
    """Асинхронные CRUD операции"""
    
    @staticmethod
    async def create_ticker_data(
        db: AsyncSession, 
        ticker_data: schemas.TickerDataCreate
    ) -> models.TickerData:
        """
        Создание новой записи о цене тикера.
        """
        db_ticker = models.TickerData(
            ticker=ticker_data.ticker.upper(),
            price=ticker_data.price,
            timestamp=ticker_data.timestamp
        )
        db.add(db_ticker)
        await db.commit()
        await db.refresh(db_ticker)
        return db_ticker
    
    @staticmethod
    async def create_bulk_ticker_data(
        db: AsyncSession,
        ticker_data_list: List[schemas.TickerDataCreate]
    ) -> List[models.TickerData]:
        """
        Пакетное создание записей о ценах.
        """
        db_tickers = [
            models.TickerData(
                ticker=data.ticker.upper(),
                price=data.price,
                timestamp=data.timestamp
            )
            for data in ticker_data_list
        ]
        db.add_all(db_tickers)
        await db.commit()
        
        for ticker in db_tickers:
            await db.refresh(ticker)
        
        return db_tickers
    
    @staticmethod
    async def get_ticker_data(
        db: AsyncSession,
        ticker: str,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[models.TickerData]:
        """
        Получение истории цен по тикеру.
        """
        query = (
            select(models.TickerData)
            .where(models.TickerData.ticker == ticker.upper())
            .order_by(desc(models.TickerData.timestamp))
            .offset(skip)
            .limit(limit)
        )
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_latest_price(
        db: AsyncSession,
        ticker: str
    ) -> Optional[models.TickerData]:
        """
        Получение последней цены по тикеру.
        """
        query = (
            select(models.TickerData)
            .where(models.TickerData.ticker == ticker.upper())
            .order_by(desc(models.TickerData.timestamp))
            .limit(1)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_price_by_date(
        db: AsyncSession,
        ticker: str,
        start_date: Optional[int] = None,
        end_date: Optional[int] = None
    ) -> Sequence[models.TickerData]:
        """
        Получение цен по тикеру с фильтром по дате.
        """
        query = select(models.TickerData).where(
            models.TickerData.ticker == ticker.upper()
        )
        
        if start_date:
            query = query.where(models.TickerData.timestamp >= start_date)
        
        if end_date:
            query = query.where(models.TickerData.timestamp <= end_date)
        
        query = query.order_by(desc(models.TickerData.timestamp))
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_all_tickers(db: AsyncSession) -> List[str]:
        """
        Получение списка всех уникальных тикеров.
        """
        query = select(models.TickerData.ticker).distinct()
        result = await db.execute(query)
        tickers = result.scalars().all()
        return list(tickers)
    
    @staticmethod
    async def get_stats(
        db: AsyncSession,
        ticker: str,
        start_date: Optional[int] = None,
        end_date: Optional[int] = None
    ) -> dict:
        """
        Получение статистики по тикеру.
        """
        from sqlalchemy import func
        
        query = select(
            func.count(models.TickerData.id).label("count"),
            func.min(models.TickerData.price).label("min_price"),
            func.max(models.TickerData.price).label("max_price"),
            func.avg(models.TickerData.price).label("avg_price"),
        ).where(models.TickerData.ticker == ticker.upper())
        
        if start_date:
            query = query.where(models.TickerData.timestamp >= start_date)
        
        if end_date:
            query = query.where(models.TickerData.timestamp <= end_date)
        
        result = await db.execute(query)
        stats = result.first()
        
        return {
            "count": stats.count if stats else 0,
            "min_price": float(stats.min_price) if stats and stats.min_price else None,
            "max_price": float(stats.max_price) if stats and stats.max_price else None,
            "avg_price": float(stats.avg_price) if stats and stats.avg_price else None,
        }
    
    @staticmethod
    async def delete_old_data(
        db: AsyncSession,
        days_to_keep: int = 30
    ) -> int:
        """
        Удаление устаревших данных.
        """
        from datetime import datetime, timedelta
        
        cutoff_timestamp = int((datetime.now() - timedelta(days=days_to_keep)).timestamp())
        
        query = (
            select(models.TickerData)
            .where(models.TickerData.timestamp < cutoff_timestamp)
        )
        result = await db.execute(query)
        old_data = result.scalars().all()
        
        for data in old_data:
            await db.delete(data)
        
        await db.commit()
        return len(old_data)

crud = AsyncCRUD()