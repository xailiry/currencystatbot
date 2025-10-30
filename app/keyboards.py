from aiogram.filters import callback_data
from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton,
                           InlineKeyboardMarkup, InlineKeyboardButton)

from aiogram.utils.keyboard import InlineKeyboardBuilder

# from app.database.requests import get_categories, get_category_item


main_reply = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text='💵 Курс криптовалют', callback_data='rates')],
    [KeyboardButton(text='ℹ️ О нас', callback_data='about')]
])

inline_user_choice = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🔍 Не нашли нужную пару?', callback_data='add_custom_pair')],
    [InlineKeyboardButton(text='🗑️ Удалить пару из избранных', callback_data='remove_pair')]
])

inline_back_to_rates = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text='🔙 Вернуться к парам', callback_data='back_to_rates')]
])
