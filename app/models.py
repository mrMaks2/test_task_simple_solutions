from sqlalchemy import Column, Integer, String, Float, BigInteger
from .database import Base


class TickerData(Base):
    __tablename__ = "ticker_data"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, index=True, nullable=False)
    price = Column(Float, nullable=False)
    timestamp = Column(BigInteger, nullable=False, index=True)
    
    def __repr__(self):
        return f"<TickerData(ticker={self.ticker}, price={self.price}, timestamp={self.timestamp})>"