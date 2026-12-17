
import asyncio
import json
import os

from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

from keyboards import main_keyboard
from states import TourSelection


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("Добавь BOT_TOKEN в файл .env")


bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


def load_tours():
    with open("tours.json", "r", encoding="utf-8") as file:
        return json.load(file)


def catalog_keyboard():
    buttons = []

    for tour in load_tours():
        buttons.append([
            InlineKeyboardButton(
                text=tour["name"],
                callback_data=f"tour_{tour['id']}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def tour_keyboard(tour_id):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Назад к каталогу",
                    callback_data="catalog"
                )
            ]
        ]
    )


def format_price(price):
    return f"{price:,}".replace(",", " ") + " сум"


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Добро пожаловать в TravelBot!\n\n"
        "Здесь ты можешь посмотреть наши туры, "
        "узнать цены и подобрать путешествие "
        "по своему бюджету.\n\n"
        "Выбери нужный раздел:",
        reply_markup=main_keyboard
    )


@dp.message(F.text == "Каталог туров")
async def show_catalog(message: Message):
    await message.answer(
        "Наш каталог туров:\n\n"
        "Выбери интересующее предложение:",
        reply_markup=catalog_keyboard()
    )


@dp.callback_query(F.data.startswith("tour_"))
async def show_tour(callback: CallbackQuery):
    tour_id = int(callback.data.split("_")[1])

    tours = load_tours()

    for tour in tours:
        if tour["id"] == tour_id:
            text = (
                f"✈️ {tour['name']}\n\n"
                f"📍 Направление: {tour['direction']}\n"
                f"📅 Длительность: {tour['duration']}\n"
                f"💰 Цена: {format_price(tour['price'])}\n\n"
                f"📝 {tour['description']}\n\n"
                "ℹ️ Данные учебные."
            )

            await callback.message.edit_text(
                text,
                reply_markup=tour_keyboard(tour_id)
            )

            await callback.answer()
            return

    await callback.answer("Тур не найден", show_alert=True)


@dp.callback_query(F.data == "catalog")
async def back_to_catalog(callback: CallbackQuery):
    await callback.message.edit_text(
        "Выбери интересующий тур:",
        reply_markup=catalog_keyboard()
    )

    await callback.answer()


@dp.message(F.text == "Подобрать тур")
async def start_selection(message: Message, state: FSMContext):
    await state.clear()

    await state.set_state(TourSelection.direction)

    await message.answer(
        "Давай подберём тебе путешествие!\n\n"
        "Напиши направление.\n"
        "Например: Самарканд, Турция, Дубай.\n\n"
        "Для отмены введи /cancel."
    )


@dp.message(TourSelection.direction)
async def get_direction(message: Message, state: FSMContext):
    direction = message.text.strip()

    if not direction:
        await message.answer("Напиши название направления.")
        return

    await state.update_data(direction=direction)

    await state.set_state(TourSelection.budget)

    await message.answer(
        "💰 Теперь напиши максимальный бюджет в сумах.\n\n"
        "Например: 3000000"
    )


@dp.message(TourSelection.budget)
async def get_budget(message: Message, state: FSMContext):
    try:
        budget = int(message.text.replace(" ", ""))

        if budget <= 0:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer(
            "Введи положительное целое число.\n"
            "Например: 3000000"
        )
        return

    data = await state.get_data()

    direction = data["direction"].lower()

    suitable_tours = [
        tour for tour in load_tours()
        if direction in tour["direction"].lower()
        and tour["price"] <= budget
    ]

    await state.clear()

    if suitable_tours:
        await message.answer(
            "🎉 Вот подходящие варианты:"
        )

        for tour in suitable_tours:
            text = (
                f"✈️ {tour['name']}\n"
                f"📍 {tour['direction']}\n"
                f"📅 {tour['duration']}\n"
                f"💰 {format_price(tour['price'])}\n\n"
                f"{tour['description']}\n"
                "ℹ️ Данные учебные."
            )

            await message.answer(text)

    else:
        await message.answer(
            "😔 К сожалению, подходящих туров нет.\n\n"
            "Попробуй изменить направление или бюджет.",
            reply_markup=main_keyboard
        )


@dp.message(F.text == "Контакты")
async def contacts(message: Message):
    await message.answer(
        "📞 Контакты туристического агентства\n\n"
        "Название: Travel Agency\n"
        "Город: Самарканд\n"
        "Телефон: +998 90 600 92 55\n"
        "Telegram: @bixaco\n\n"
        "Это учебные контактные данные.\n\n"
        "Для консультации свяжитесь с сотрудником агентства."
    )


@dp.message(F.text == "Помощь")
async def help_command(message: Message):
    await message.answer(
        "❓ Помощь по TravelBot\n\n"
        "🌍 Каталог туров — просмотр предложений.\n"
        "🔎 Подобрать тур — поиск по направлению и бюджету.\n"
        "📞 Контакты — информация об агентстве.\n\n"
        "Для отмены подбора используй /cancel."
    )


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()

    if current_state is None:
        await message.answer(
            "Сейчас нет активного подбора тура.",
            reply_markup=main_keyboard
        )
        return

    await state.clear()

    await message.answer(
        "Подбор тура отменён.",
        reply_markup=main_keyboard
    )


async def main():
    print("TRAVEL BOT STARTED")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
