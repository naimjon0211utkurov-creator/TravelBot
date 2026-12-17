from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Каталог туров ")],
        [KeyboardButton(text="Подобрать тур ")],
        [KeyboardButton(text="Контакты ")],
        [KeyboardButton(text="Помощь ")]
    ],
    resize_keyboard=True
)