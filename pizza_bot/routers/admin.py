import os
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from db import new_orders, finish_order

router = Router()


def is_admin(message):
    admin_id = os.getenv("ADMIN_ID", "")
    return admin_id.isdigit() and message.from_user.id == int(admin_id)


@router.message(Command("admin"))
async def admin(message: Message):
    if not is_admin(message):
        await message.answer("Нет доступа")
        return
    await message.answer("/orders - новые заказы\n/done НОМЕР - заказ готов")


@router.message(Command("orders"))
async def orders(message: Message):
    if not is_admin(message):
        await message.answer("Нет доступа")
        return

    items = new_orders()
    if not items:
        await message.answer("Новых заказов нет")
        return

    text = "Новые заказы:\n\n"
    for order_id, name, phone, address, pizza, count, total in items:
        text += (
            f"№{order_id} - {pizza} x{count}\n"
            f"{name}, {phone}\n{address}\n"
            f"{total} сум\n\n"
        )
    await message.answer(text)


@router.message(Command("done"))
async def done(message: Message):
    if not is_admin(message):
        await message.answer("Нет доступа")
        return

    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Пример: /done 1")
        return

    if finish_order(int(parts[1])):
        await message.answer("Заказ отмечен как готовый")
    else:
        await message.answer("Новый заказ с таким номером не найден")
