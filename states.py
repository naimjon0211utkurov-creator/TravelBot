# это функция помогает запоминать, на каком 
# этапе диалога находится пользователь.

from aiogram.fsm.state import State, StatesGroup


class TourSelection(StatesGroup):
    direction = State()
    budget = State()