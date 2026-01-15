from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from .. import schemas
from ..database import get_db
from ..crud import crud

router = APIRouter()


@router.get("/ticker/{ticker}/history", response_model=schemas.TickerDataList)
async def get_ticker_history(
    ticker: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение истории цен по тикеру (асинхронно).
    """
    try:
        data = await crud.get_ticker_data(db, ticker=ticker, skip=skip, limit=limit)
        return schemas.TickerDataList(
            data=list(data),  # Преобразуем Sequence в List
            count=len(data)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/ticker/{ticker}/latest", response_model=schemas.PriceResponse)
async def get_latest_price(
    ticker: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Получение последней цены по тикеру (асинхронно).
    """
    try:
        data = await crud.get_latest_price(db, ticker=ticker)
        if not data:
            raise HTTPException(
                status_code=404,
                detail=f"No data found for ticker {ticker}"
            )
        return schemas.PriceResponse.from_model(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/ticker/{ticker}/filter", response_model=schemas.TickerDataList)
async def get_price_by_date(
    ticker: str,
    start_date: Optional[int] = Query(None, description="Start timestamp (UNIX)"),
    end_date: Optional[int] = Query(None, description="End timestamp (UNIX)"),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение цен по тикеру с фильтром по дате (асинхронно).
    """
    try:
        data = await crud.get_price_by_date(
            db,
            ticker=ticker,
            start_date=start_date,
            end_date=end_date
        )
        return schemas.TickerDataList(
            data=list(data),
            count=len(data)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tickers")
async def get_available_tickers(db: AsyncSession = Depends(get_db)):
    """
    Получение списка доступных тикеров (асинхронно).
    """
    tickers = await crud.get_all_tickers(db)
    return {"tickers": tickers}


@router.get("/ticker/{ticker}/stats")
async def get_ticker_stats(
    ticker: str,
    start_date: Optional[int] = Query(None, description="Start timestamp (UNIX)"),
    end_date: Optional[int] = Query(None, description="End timestamp (UNIX)"),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение статистики по тикеру (асинхронно).
    """
    try:
        stats = await crud.get_stats(db, ticker=ticker, start_date=start_date, end_date=end_date)
        return {
            "ticker": ticker,
            "period": {
                "start_date": start_date,
                "end_date": end_date,
            },
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))