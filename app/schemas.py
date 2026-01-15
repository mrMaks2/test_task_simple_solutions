from pydantic import BaseModel, field_validator, ConfigDict
from datetime import datetime
from typing import List, Optional


class TickerDataBase(BaseModel):
    ticker: str
    price: float
    timestamp: int
    
    @field_validator('ticker')
    @classmethod
    def validate_ticker(cls, v):
        valid_tickers = ['BTC-USD', 'ETH-USD', 'btc_usd', 'eth_usd']
        if v.upper() not in [t.upper() for t in valid_tickers]:
            raise ValueError(f'Ticker must be one of {valid_tickers}')
        return v.upper()


class TickerDataCreate(TickerDataBase):
    pass


class TickerDataResponse(TickerDataBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)


class TickerDataList(BaseModel):
    data: List[TickerDataResponse]
    count: int


class PriceResponse(BaseModel):
    ticker: str
    price: float
    timestamp: int
    human_time: str
    
    @classmethod
    def from_model(cls, model):
        return cls(
            ticker=model.ticker,
            price=model.price,
            timestamp=model.timestamp,
            human_time=datetime.fromtimestamp(model.timestamp).isoformat()
        )