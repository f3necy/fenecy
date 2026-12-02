import asyncio
import os
import random
import sqlite3
import hashlib

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

from pathlib import Path

folder = Path(__file__).resolve().parent
env_file = folder / ".env"
if not env_file.is_file():
    env_file = folder / "pizza_bot" / ".env"
load_dotenv(env_file)
token = os.getenv("TOKEN")

if not token:
    raise RuntimeError("Токен не найден. Создай файл .env рядом со step_aiogram_bot.py и добавь TOKEN=твой_токен_от_BotFather")

bot = Bot(token=token)
dp = Dispatcher()

waiting = {}
users = {}


@dp.message(Command("start"))
async def start(message: Message):
    await message.answer("/square /upper /name /удача /register /find")


@dp.message(Command("square"))
async def square(message: Message):
    waiting[message.from_user.id] = "square"
    await message.answer("Напиши число")


@dp.message(Command("upper"))
async def upper(message: Message):
    waiting[message.from_user.id] = "upper"
    await message.answer("Напиши слово")


@dp.message(Command("name"))
async def name(message: Message):
    waiting[message.from_user.id] = "name"
    await message.answer("Напиши имя")


@dp.message(Command("luck"))
@dp.message(Command("удача"))
async def luck(message: Message):
    number = random.randint(1, 12)
    if number == 3 or number == 9 or number == 12:
        await message.answer("Ты выиграл! Выпало " + str(number))
    else:
        await message.answer("Попытайся еще раз. Выпало " + str(number))


@dp.message(Command("register"))
async def register(message: Message):
    user_id = message.from_user.id
    users[user_id] = {}
    waiting[user_id] = "reg_name"
    await message.answer("Введи имя")


@dp.message(Command("find"))
async def find(message: Message):
    waiting[message.from_user.id] = "find"
    await message.answer("Введи логин")


@dp.message(Command("cancel"))
async def cancel(message: Message):
    waiting.pop(message.from_user.id, None)
    users.pop(message.from_user.id, None)
    await message.answer("Отменено")


@dp.message()
async def messages(message: Message):
    user_id = message.from_user.id
    text = message.text

    if not text:
        await message.answer("Отправь текст")
        return

    step = waiting.get(user_id)

    if step == "square":
        try:
            number = int(text)
            await message.answer(str(number * number))
            waiting.pop(user_id, None)
        except ValueError:
            await message.answer("Напиши число")

    elif step == "upper":
        await message.answer(text.upper())
        waiting.pop(user_id, None)

    elif step == "name":
        await message.answer("Тебя зовут " + text)
        waiting.pop(user_id, None)

    elif step == "reg_name":
        users[user_id]["name"] = text
        waiting[user_id] = "reg_login"
        await message.answer("Введи логин")

    elif step == "reg_login":
        users[user_id]["login"] = text
        waiting[user_id] = "reg_password"
        await message.answer("Введи учебный пароль, не свой настоящий")

    elif step == "reg_password":
        name = users[user_id]["name"]
        login = users[user_id]["login"]
        password = hashlib.sha256(text.encode()).hexdigest()
        try:
            with sqlite3.connect(folder / "step_users.db") as db:
                db.execute(
                    "INSERT INTO users (name, login, password_hash) VALUES (?, ?, ?)",
                    (name, login, password)
                )
            await message.answer("Пользователь сохранен")
        except sqlite3.IntegrityError:
            await message.answer("Такой логин уже есть")
        waiting.pop(user_id, None)
        users.pop(user_id, None)

    elif step == "find":
        with sqlite3.connect(folder / "step_users.db") as db:
            result = db.execute(
                "SELECT name FROM users WHERE login = ?", (text,)
            ).fetchone()
        if result:
            await message.answer("Имя пользователя: " + result[0])
        else:
            await message.answer("Пользователь не найден")
        waiting.pop(user_id, None)

    else:
        await message.answer("Напиши /start")


async def main():
    with sqlite3.connect(folder / "step_users.db") as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, login TEXT UNIQUE, password_hash TEXT)"
        )
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
