from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext

from db import get_menu, get_pizza, save_order, my_orders
from states import Order

router = Router()


@router.message(Command("start"))
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Добро пожаловать в нашу пиццерию! 🍕\n\n"
        "/menu - посмотреть меню\n"
        "/order - заказать пиццу\n"
        "/myorders - мои заказы\n"
        "/cancel - отменить заказ\n"
        "/id - мой Telegram ID"
    )


@router.message(Command("id"))
async def user_id(message: Message):
    await message.answer(f"Твой ID: {message.from_user.id}")


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Заказ отменен")


@router.message(Command("menu", "order"))
async def menu(message: Message, state: FSMContext):
    await state.clear()
    pizzas = get_menu()
    text = "Наше меню 🍕\n\n"
    buttons = []

    for pizza_id, name, price in pizzas:
        text += f"{name} - {price:,} сум\n".replace(",", " ")
        buttons.append([
            InlineKeyboardButton(
                text=f"Заказать {name}",
                callback_data=f"pizza:{pizza_id}"
            )
        ])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("pizza:"))
async def choose_pizza(call: CallbackQuery, state: FSMContext):
    await call.answer()
    pizza_id = int(call.data.split(":")[1])
    pizza = get_pizza(pizza_id)

    if not pizza:
        await call.message.answer("Этой пиццы нет в меню")
        return

    await state.clear()
    await state.update_data(pizza=pizza[1], price=pizza[2])
    await state.set_state(Order.quantity)
    await call.message.answer(f"Ты выбрал {pizza[1]}. Сколько штук? (1-20)")


@router.message(Order.quantity)
async def quantity(message: Message, state: FSMContext):
    try:
        count = int(message.text or "")
    except ValueError:
        await message.answer("Напиши число от 1 до 20")
        return

    if count < 1 or count > 20:
        await message.answer("Можно заказать от 1 до 20 пицц")
        return

    await state.update_data(quantity=count)
    await state.set_state(Order.name)
    await message.answer("Как тебя зовут?")


@router.message(Order.name)
async def name(message: Message, state: FSMContext):
    if not message.text or not message.text.strip():
        await message.answer("Напиши имя текстом")
        return

    await state.update_data(name=message.text.strip())
    await state.set_state(Order.phone)
    await message.answer("Напиши номер телефона")


@router.message(Order.phone)
async def phone(message: Message, state: FSMContext):
    if not message.text or not message.text.strip():
        await message.answer("Напиши номер телефона текстом")
        return

    await state.update_data(phone=message.text.strip())
    await state.set_state(Order.address)
    await message.answer("Напиши адрес доставки")


@router.message(Order.address)
async def address(message: Message, state: FSMContext):
    if not message.text or not message.text.strip():
        await message.answer("Напиши адрес текстом")
        return

    await state.update_data(address=message.text.strip())
    data = await state.get_data()
    total = data["price"] * data["quantity"]

    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Подтвердить", callback_data="confirm:yes"),
        InlineKeyboardButton(text="Отмена", callback_data="confirm:no")
    ]])

    await state.set_state(Order.confirm)
    await message.answer(
        f"Проверь заказ:\n"
        f"Пицца: {data['pizza']}\n"
        f"Количество: {data['quantity']}\n"
        f"Имя: {data['name']}\n"
        f"Телефон: {data['phone']}\n"
        f"Адрес: {data['address']}\n"
        f"Итого: {total:,} сум".replace(",", " "),
        reply_markup=keyboard
    )


@router.callback_query(F.data.startswith("confirm:"))
async def confirm(call: CallbackQuery, state: FSMContext):
    await call.answer()

    if await state.get_state() != Order.confirm.state:
        await call.message.answer("Начни новый заказ через /order")
        return

    if call.data == "confirm:no":
        await state.clear()
        await call.message.answer("Заказ отменен")
        return

    data = await state.get_data()
    total = data["price"] * data["quantity"]

    # сохраняем заказ только после подтверждения
    order_id = save_order(
        call.from_user.id, data["name"], data["phone"],
        data["address"], data["pizza"], data["quantity"], total
    )
    await state.clear()
    await call.message.answer(f"Заказ №{order_id} принят! Спасибо 🍕")


@router.message(Command("myorders"))
async def orders(message: Message):
    items = my_orders(message.from_user.id)
    if not items:
        await message.answer("У тебя пока нет заказов")
        return

    text = "Твои последние заказы:\n\n"
    for order_id, pizza, count, total, status in items:
        text += f"№{order_id}: {pizza} x{count}, {total} сум - {status}\n"
    await message.answer(text)
