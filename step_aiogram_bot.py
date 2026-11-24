import asyncio
import os
import random
import sqlite3
import hashlib
import secrets
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
dp = Dispatcher()
database = Path(__file__).with_name("step_users.db")


class Form(StatesGroup):
    square = State()
    upper = State()
    name = State()
    login = State()
    password = State()
    search = State()
    register = State()


@dp.message(Command("start", "cancel"))
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("/square\n/upper\n/name\n/luck или /удача\n/register\n/find")


@dp.message(Command("square"))
async def square_start(message: Message, state: FSMContext):
    await state.set_state(Form.square)
    await message.answer("Введи число")


@dp.message(Form.square, F.text)
async def square(message: Message, state: FSMContext):
    try:
        number = int(message.text)
    except ValueError:
        await message.answer("Введи целое число")
        return
    await message.answer(str(number ** 2))
    await state.clear()


@dp.message(Command("upper"))
async def upper_start(message: Message, state: FSMContext):
    await state.set_state(Form.upper)
    await message.answer("Введи слово")


@dp.message(Form.upper, F.text)
async def upper(message: Message, state: FSMContext):
    await message.answer(message.text.upper())
    await state.clear()


@dp.message(Command("name"))
async def name_start(message: Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer("Введи имя")


@dp.message(Form.name, F.text)
async def name(message: Message, state: FSMContext):
    await message.answer(f"Тебя зовут {message.text}")
    await state.clear()


@dp.message(Command("luck"))
@dp.message(F.text == "/удача")
async def luck(message: Message):
    number = random.randint(1, 12)
    if number in (3, 9, 12):
        await message.answer(f"Выпало {number}. Ты выиграл!")
    else:
        await message.answer(f"Выпало {number}. Попытайся еще раз")


@dp.message(Command("register"))
async def register(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Form.register)
    await message.answer("Введи имя")


@dp.message(Form.register, F.text)
async def register_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(Form.login)
    await message.answer("Введи логин")


@dp.message(Form.login, F.text)
async def register_login(message: Message, state: FSMContext):
    await state.update_data(login=message.text.strip())
    await state.set_state(Form.password)
    await message.answer("Введи учебный пароль, не настоящий")


@dp.message(Form.password, F.text)
async def register_password(message: Message, state: FSMContext):
    data = await state.get_data()
    salt = secrets.token_bytes(16)
    password = hashlib.pbkdf2_hmac("sha256", message.text.encode(), salt, 600000)
    password_hash = salt.hex() + ":" + password.hex()
    connection = sqlite3.connect(database)
    try:
        connection.execute(
            "INSERT INTO users (name, login, password_hash) VALUES (?, ?, ?)",
            (data["name"], data["login"], password_hash)
        )
        connection.commit()
        await message.answer("Пользователь сохранён")
    except sqlite3.IntegrityError:
        await message.answer("Логин уже занят")
    finally:
        connection.close()
        await state.clear()


@dp.message(Command("find"))
async def find_start(message: Message, state: FSMContext):
    await state.set_state(Form.search)
    await message.answer("Введи логин")


@dp.message(Form.search, F.text)
async def find(message: Message, state: FSMContext):
    connection = sqlite3.connect(database)
    user = connection.execute(
        "SELECT name FROM users WHERE login = ?", (message.text.strip(),)
    ).fetchone()
    connection.close()
    if user:
        await message.answer(f"Имя пользователя: {user[0]}")
    else:
        await message.answer("Пользователь не найден")
    await state.clear()


@dp.message()
async def other(message: Message):
    await message.answer("Выбери команду: /start")


async def main():
    connection = sqlite3.connect(database)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, login TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL)"
    )
    connection.commit()
    connection.close()
    async with Bot(token=os.getenv("TOKEN")) as bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())