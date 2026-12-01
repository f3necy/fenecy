from aiogram.fsm.state import State, StatesGroup

class Order(StatesGroup):
    quantity = State()
    name = State()
    phone = State()
    address = State()
    confirm = State()
