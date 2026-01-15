import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import create_tables


async def init_db():
    """Асинхронная инициализация базы данных"""
    print("Creating database tables...")
    await create_tables()
    print("Tables created successfully!")


if __name__ == "__main__":
    asyncio.run(init_db())