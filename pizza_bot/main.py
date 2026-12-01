import asyncio
import os
from pathlib import Path
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
from db import create_tables
from routers.customer import router as customer_router
from routers.admin import router as admin_router

load_dotenv(Path(__file__).with_name(".env"))
dp = Dispatcher()
dp.include_router(customer_router)
dp.include_router(admin_router)

async def main():
    # сначала создаем базу данных
    create_tables()
    token = os.getenv("TOKEN")
    if not token:
        print("Добавь TOKEN в файл .env")
        return
    async with Bot(token=token) as bot:
        print("Пиццерия запущена")
        await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
