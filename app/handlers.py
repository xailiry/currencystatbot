import asyncio

from aiogram import F, Router
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command

import app.database.requests as rq
from app.keyboards import main_reply, inline_user_choice, inline_back_to_rates
from app.services.binance_api import SimpleBinanceAPI

from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from app.utils.logger import logger

router = Router()


class AddPair(StatesGroup):
    waiting_for_pair = State()


class RemovePair(StatesGroup):
    removing_pair = State()


@router.message(CommandStart())
async def cmd_start(message: Message):
    logger.info(f"Пользователь {message.from_user.full_name} ({message.from_user.id}) запустил бота")
    await rq.set_user(message.from_user.id)

    welcome_text = """
🤖 <b>Привет, {first_name}!</b> 
Рад видеть тебя в <b>CurrencyBot</b>! 💫

Я помогу тебе следить за курсами криптовалют:

• 💰 <b>Мгновенные курсы</b> - актуальные данные с Binance
• ⭐ <b>Избранные пары</b> - следи за нужными криптовалютами
• 🚀 <b>Быстрые обновления</b> - каждые 5 секунд

Выбери, что тебя интересует ⤵️
    """.format(first_name=message.from_user.first_name or "друг")

    await message.answer(welcome_text, reply_markup=main_reply, parse_mode='HTML')


def get_quote_currency(pair: str) -> str:
    """определение валюты котировки"""
    # список распространенных валют котировки (от самых длинных к коротким)
    common_currencies = [
        'USDT', 'BUSD', 'USDC', 'TUSD',  # 4 символа
        'USD', 'RUB', 'EUR', 'UAH', 'KZT', 'TRY', 'BTC', 'ETH', 'BNB',  # 3 символа
        'GBP', 'JPY', 'AUD', 'CAD', 'CHF', 'CNY'  # 3 символа
    ]

    # проверяем
    for currency in common_currencies:
        if pair.endswith(currency):
            return currency

    # Если не нашли, берем последние 3-4 символа
    return pair[-4:] if len(pair) >= 4 else pair


@router.message(F.text == '💵 Курс криптовалют')
async def cmd_rate(message: Message):
    logger.info(f"Пользователь {message.from_user.id} запросил курсы")

    try:
        API = SimpleBinanceAPI()

        btc_task = asyncio.create_task(API.get_json("BTCUSDT"))
        eth_task = asyncio.create_task(API.get_json("ETHUSDT"))

        favorite_pairs = await rq.get_user_favorites(message.from_user.id)

        favorite_tasks = []
        for favorite in favorite_pairs:
            favorite_tasks.append(asyncio.create_task(API.get_json(favorite.pair)))

        btc_data, eth_data = await asyncio.gather(btc_task, eth_task)
        favorite_data = await asyncio.gather(*favorite_tasks)

        # функция для правильного форматирования цены
        def format_crypto_price(price_str: str) -> str:
            try:
                price = float(price_str)

                if price >= 1000:
                    return f"{round(price):,}"  # BTC: 50,123
                elif price >= 100:
                    return f"{price:,.1f}"  # ETH: 3,500.5
                elif price >= 10:
                    return f"{price:,.2f}"  # BNB: 350.50
                elif price >= 1:
                    return f"{price:,.3f}"  # TON: 2.234
                elif price >= 0.1:
                    return f"{price:,.4f}"  # SHIB: 0.1234
                elif price >= 0.01:
                    return f"{price:,.5f}"  # дробные: 0.01234
                elif price >= 0.001:
                    return f"{price:,.6f}"  # дробные: 0.001234
                else:
                    return f"{price:,.8f}"  # очень мелкие: 0.00001234
            except:
                return "N/A"

        # обрабатываем данные с правильным форматированием
        btc_price = format_crypto_price(btc_data['price']) if btc_data else "N/A"
        eth_price = format_crypto_price(eth_data['price']) if eth_data else "N/A"

        text = f'''💎 <b>Курсы криптовалют</b>

<b>Основные пары:</b>

├ ₿ Bitcoin:   <b>{btc_price}</b> USDT
├ ⎊ Ethereum:  <b>{eth_price}</b> USDT

<b>Избранные пары:</b>'''

        if favorite_data:
            for i, favorite in enumerate(favorite_data):
                if favorite and 'price' in favorite and 'symbol' in favorite:
                    price = format_crypto_price(favorite['price'])
                    pair_symbol = favorite['symbol']

                    currency = get_quote_currency(pair_symbol)

                    text += f"\n├ {pair_symbol}: <b>{price}</b> {currency}"
        else:
            text += "\n└ 📭 Пока ничего нет"
            text += "\n💡 Нажмите кнопку ниже, чтобы добавить пары в избранные"

        # отправляем сообщение
        await message.answer(text, parse_mode='HTML', reply_markup=inline_user_choice)
        logger.info(f"Курсы успешно отправлены пользователю {message.from_user.id}")

    except Exception as e:
        logger.error(f'Ошибка при запросе курсов: {e}')
        await message.answer("❌ Произошла ошибка при получении курсов")


@router.callback_query(F.data == 'add_custom_pair')
async def add_custom_pair(callback: CallbackQuery, state: FSMContext):
    logger.info(f"Пользователь {callback.from_user.id} начал добавление пары")
    await callback.answer()

    # устанавливаем состояние "ожидания ввода пары"
    await state.set_state(AddPair.waiting_for_pair)

    await callback.message.answer(
        "💡 <b>Введите торговую пару в формате BTCUSDT:</b>\n\n"
        "Примеры:\n• <code>BTCUSDT</code>\n• <code>ETHRUB</code>\n• <code>SOLBTC</code>\n\n"
        "📊 <i>Доступные пары: Binance</i>\n"
        "❌ <i>Для отмены введите /cancel</i>",
        parse_mode='HTML'
    )


# обработчик отмены
@router.message(AddPair.waiting_for_pair, Command('cancel'))
async def cancel_add_pair(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Добавление пары отменено")


@router.callback_query(F.data == 'remove_pair')
async def start_remove_pair(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(RemovePair.removing_pair)

    await callback.message.answer(
        "Введите название пары которую хотите удалить:\n\n"
        "Пример: <code>BTCUSDT</code>\n"
        "❌ Для отмены введите /cancel",
        parse_mode='HTML'
    )


@router.message(RemovePair.removing_pair, Command('cancel'))
async def cancel_remove_pair(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Удаление пары отменено")


@router.message(RemovePair.removing_pair)
async def handle_remove_pair(message: Message, state: FSMContext):
    pair = message.text.upper().replace('/', '').replace('\\', '').replace(' ', '')

    # Простая проверка длины
    if len(pair) < 5 or len(pair) > 15:
        await message.answer("❌ Неверный формат пары! Пример: BTCUSDT\nПопробуйте еще раз:")
        return  # ← НЕ очищаем состояние!

    # Пытаемся удалить пару
    result = await rq.remove_favorite_pair(message.from_user.id, pair)

    if result == 'success':
        await message.answer(f"✅ Пара <b>{pair}</b> удалена из избранного!",
                             parse_mode='HTML', reply_markup=inline_back_to_rates)
        await state.clear()  # ← Очищаем состояние только при успехе
    elif result == 'pair_not_found':
        await message.answer(f"❌ Пара <b>{pair}</b> не найдена в избранном!\nПопробуйте еще раз:",
                             parse_mode='HTML')
        # ← НЕ очищаем состояние, ждем новую попытку
    elif result == 'error':
        await message.answer("❌ Ошибка при удалении пары\nПопробуйте еще раз:")
        # ← НЕ очищаем состояние


@router.message(AddPair.waiting_for_pair)
async def handle_custom_pair(message: Message, state: FSMContext):
    # убрать все лишнее и к upper
    pair = message.text.upper().replace('/', '').replace('\\', '').replace(' ', '')

    logger.info(f"Пользователь {message.from_user.id} добавил пару: {pair}")

    API = SimpleBinanceAPI()
    is_valid = await API.get_json(pair) is not None

    if is_valid:
        result = await rq.add_favorite_pair(message.from_user.id, pair)

        if result == "success":
            await message.answer(f"✅ Пара <b>{pair}</b> добавлена в избранное!", parse_mode='HTML',
                                 reply_markup=inline_back_to_rates)
        elif result == "limit_reached":
            favorite_pairs = await rq.get_user_favorites(message.from_user.id)
            current_count = len(favorite_pairs)
            await message.answer(
                f"❌ <b>Достигнут лимит избранных пар!</b>\n\n"
                f"У вас уже <b>{current_count}/12</b> пар в избранном.\n"
                f"Чтобы добавить новую, сначала удалите одну из существующих.",
                parse_mode='HTML'
            )
        elif result == "already_exists":
            await message.answer(f"❌ Пара <b>{pair}</b> уже есть в избранном!", parse_mode='HTML')

        await state.clear()
    else:
        await message.answer("❌ Пара не найдена на Binance! Попробуйте еще раз:")


# возврат к курсам
@router.callback_query(F.data == 'back_to_rates')
async def back_to_rates(callback: CallbackQuery):
    await callback.answer()

    #  фейк сообщение с правильным from_user
    class FakeMessage:
        def __init__(self, callback):
            self.from_user = callback.from_user
            self.answer = callback.message.answer

    fake_message = FakeMessage(callback)
    await cmd_rate(fake_message)


@router.message(F.text == 'ℹ️ О нас')
async def cmd_about(message: Message):
    await message.answer("""
🤖 <b>О проекте CurrencyBot</b>

Это мой первый пет-проект в мире Telegram-ботов! 

💻 <b>Разработчик:</b> Кирилл Богатов
🎯 <b>Возраст:</b> 16 лет  
📍 <b>Город:</b> Санкт-Петербург
👨‍💻 <b>Уровень:</b> Junior разработчик

🚀 <b>Цель проекта:</b> 
Изучить работу с aiogram!

📂 <b>GitHub:</b> https://github.com/xailiry

💫 <i>Бот создан с любовью к коду и желанием развиваться в разработке!</i>
    """, parse_mode='HTML')
