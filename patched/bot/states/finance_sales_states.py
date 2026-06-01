from aiogram.fsm.state import State, StatesGroup

class MoneyFlow(StatesGroup):
    partner = State()
    amount = State()
    currency = State()
    method = State()
    description = State()
    comment = State()
    confirm = State()

class SaleFlow(StatesGroup):
    product = State()
    warehouse = State()
    quantity = State()
    unit = State()
    price = State()
    customer = State()
    payment_type = State()
    paid_amount = State()
    due_date = State()
    comment = State()
    confirm = State()
