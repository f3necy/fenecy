import asyncio
import os
import random
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name("keyboard_bot.env"))
dp = Dispatcher()
waiting = {}


@dp.message(Command("start"))
async def start(message: Message):
    waiting.pop(message.from_user.id, None)
    await message.answer(
        "/actions - сообщения\n"
        "/colors - цвета\n"
        "/calc - калькулятор\n"
        "/numbers - случайные числа\n"
        "/languages - языки\n"
        "/buttons - кнопки 1-6\n"
        "/pages - навигация"
    )


@dp.message(Command("actions"))
async def actions(message: Message):
    kb = ReplyKeyboardBuilder()
    for word in ["Привет", "Пока", "Как дела?"]:
        kb.button(text=word)
    kb.adjust(3)
    await message.answer("Выберите действие", reply_markup=kb.as_markup(resize_keyboard=True))


@dp.message(F.text.in_(["Привет", "Пока", "Как дела?"]))
async def action_answer(message: Message):
    answers = {
        "Привет": "Привет!",
        "Пока": "Пока!",
        "Как дела?": "Всё хорошо!"
    }
    await message.answer(answers[message.text])


@dp.message(Command("colors"))
async def colors(message: Message):
    kb = ReplyKeyboardBuilder()
    for color in ["Красный", "Зелёный", "Синий"]:
        kb.button(text=color)
    kb.adjust(3)
    await message.answer("Выберите цвет", reply_markup=kb.as_markup(resize_keyboard=True))


@dp.message(F.text.in_(["Красный", "Зелёный", "Синий"]))
async def color_answer(message: Message):
    await message.answer(message.text)


@dp.message(Command("calc"))
async def calc(message: Message):
    waiting[message.from_user.id] = {"step": "first"}
    await message.answer("Введи первое число")


@dp.message(Command("numbers"))
async def numbers(message: Message):
    waiting[message.from_user.id] = {"step": "numbers"}
    await message.answer("Введи количество кнопок")


@dp.message(Command("languages"))
async def languages(message: Message):
    kb = InlineKeyboardBuilder()
    for language in ["Python", "Java", "JavaScript"]:
        kb.button(text=language, callback_data="lang:" + language)
    kb.adjust(3)
    await message.answer("Выберите язык программирования", reply_markup=kb.as_markup())


@dp.callback_query(F.data.startswith("lang:"))
async def language_answer(call: CallbackQuery):
    await call.answer()
    await call.message.answer("Вы выбрали " + call.data.split(":", 1)[1])


@dp.message(Command("buttons"))
async def buttons(message: Message):
    kb = InlineKeyboardBuilder()
    for number in range(1, 7):
        kb.button(text=str(number), callback_data="button:" + str(number))
    kb.adjust(3)
    await message.answer("Выберите кнопку", reply_markup=kb.as_markup())


@dp.callback_query(F.data.startswith("button:"))
async def button_answer(call: CallbackQuery):
    await call.answer()
    await call.message.answer("Вы нажали на кнопку " + call.data.split(":", 1)[1])


@dp.message(Command("pages"))
async def pages(message: Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Назад", callback_data="page:back")
    kb.button(text="🏠 Главная", callback_data="page:home")
    kb.button(text="➡️ Вперёд", callback_data="page:next")
    kb.adjust(3)
    await message.answer("Навигация", reply_markup=kb.as_markup())


@dp.callback_query(F.data.startswith("page:"))
async def page_answer(call: CallbackQuery):
    await call.answer()
    answers = {
        "back": "Предыдущая страница",
        "home": "Главная страница",
        "next": "Следующая страница"
    }
    await call.message.answer(answers[call.data.split(":", 1)[1]])


@dp.callback_query(F.data.startswith("calc:"))
async def calculate(call: CallbackQuery):
    await call.answer()
    user_id = call.from_user.id
    data = waiting.get(user_id)
    if not data or data.get("step") != "operation":
        await call.message.answer("Начни заново: /calc")
        return

    a = data["first"]
    b = data["second"]
    op = call.data.split(":", 1)[1]
    if op == "+":
        result = a + b
    elif op == "-":
        result = a - b
    elif op == "*":
        result = a * b
    else:
        if b == 0:
            await call.message.answer("На ноль делить нельзя")
            waiting.pop(user_id, None)
            return
        result = a / b

    await call.message.answer(f"{a:g} {op} {b:g} = {result:g}")
    waiting.pop(user_id, None)


@dp.message()
async def handle_text(message: Message):
    if not message.text:
        return
    user_id = message.from_user.id
    data = waiting.get(user_id)
    if not data:
        await message.answer("Напиши /start")
        return

    step = data["step"]

    if step == "numbers":
        try:
            count = int(message.text)
        except ValueError:
            await message.answer("Введи целое число")
            return
        if count < 1 or count > 100:
            await message.answer("Введи число от 1 до 100")
            return
        kb = InlineKeyboardBuilder()
        for i in range(count):
            kb.button(text=str(random.randint(1, 100)), callback_data="random:" + str(i))
        kb.adjust(4)
        await message.answer("Случайные числа", reply_markup=kb.as_markup())
        waiting.pop(user_id, None)
        return

    if step == "operation":
        await message.answer("Нажми на кнопку с действием")
        return

    try:
        number = float(message.text.replace(",", "."))
    except ValueError:
        await message.answer("Введи число")
        return

    if step == "first":
        data["first"] = number
        data["step"] = "second"
        await message.answer("Введи второе число")
    elif step == "second":
        data["second"] = number
        data["step"] = "operation"
        kb = InlineKeyboardBuilder()
        for op in ["+", "-", "*", "/"]:
            kb.button(text=op, callback_data="calc:" + op)
        kb.adjust(4)
        await message.answer("Выбери действие", reply_markup=kb.as_markup())


@dp.callback_query(F.data.startswith("random:"))
async def random_button(call: CallbackQuery):
    await call.answer()


async def main():
    token = os.getenv("TOKEN")
    if not token:
        print("Добавь TOKEN в keyboard_bot.env")
        return
    async with Bot(token=token) as bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())