from aiogram.fsm.state import State, StatesGroup

class StockEntryFlow(StatesGroup):
    product = State()
    warehouse = State()
    quantity = State()
    unit = State()
    price = State()
    supplier = State()
    payment_type = State()
    paid_amount = State()
    vehicle_number = State()
    driver_name = State()
    document_number = State()
    comment = State()
    confirm = State()

class StockOutputFlow(StatesGroup):
    product = State()
    warehouse = State()
    quantity = State()
    unit = State()
    output_type = State()
    receiver = State()
    purpose = State()
    comment = State()
    confirm = State()
