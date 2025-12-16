import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import LabeledPrice, PreCheckoutQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# --- НАСТРОЙКИ ---
API_TOKEN = '8325297555:AAEJkNySLZkBIpz5Y64ktM9D1E1jbI2681Q'
ADMIN_ID = 8451383116  # Твой ID (узнай у @userinfobot)
CHANNEL_ID = '@fiz_numbers666'

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Состояния для ввода суммы
class Payment(StatesGroup):
    waiting_for_amount = State()

# Проверка подписки
async def check_sub(user_id):
    try:
        chat_member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return chat_member.status in ['member', 'administrator', 'creator']
    except Exception:
        return False

@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    is_sub = await check_sub(message.from_user.id)
    if not is_sub:
        await message.answer(f"❌ Сначала подпишись на канал {CHANNEL_ID}, чтобы пользоваться ботом!")
        return

    rules = (
        "⚠️ **Правила и условия (ОБЯЗАТЕЛЬНО К ПРОЧТЕНИЮ):**\n\n"
        "1) Если ты прислал звёзды до того как пошёл покупать физ номер — это не будет считаться как оплата. "
        "Сначала напиши @MrVudik, и чтобы он тебе ответил и сказал, что можно уже платить. А иначе возврата средств не будет!\n"
        "2) Если ты прислал звёзды, но не написал @MrVudik — это будет считаться пожертвованием. Возврата средств не будет.\n"
        "3) Если вы скинете больше, чем нужно было к оплате, то это будет считаться чаевыми.\n"
        "4) Если скинете меньше, мы не выдадим товар, вам нужно доплатить оставшуюся сумму.\n"
        "5) **Возврата звёзд нет!**"
    )
    
    kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="✅ Согласен, ввести сумму", callback_data="accept_rules")]
    ])
    await message.answer(rules, reply_markup=kb, parse_mode="Markdown")

@dp.callback_query(F.data == "accept_rules")
async def ask_amount(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите количество звёзд для оплаты (от 50 до 20 000):")
    await state.set_state(Payment.waiting_for_amount)
    await callback.answer()

@dp.message(Payment.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Пожалуйста, введите число цифрами.")
        return
    
    amount = int(message.text)
    
    if amount < 50 or amount > 20000:
        await message.answer("Сумма должна быть от 50 до 20 000 звёзд. Попробуйте снова:")
        return

    await state.clear()
    
    # Выставляем счет на введенную сумму
    await bot.send_invoice(
        chat_id=message.from_user.id,
        title="Оплата за физ. номер",
        description=f"Оплата в размере {amount} звёзд",
        payload="stars_custom_payment",
        currency="XTR",
        prices=[LabeledPrice(label="Stars", amount=amount)],
        provider_token=""
    )

@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def success_payment(message: types.Message):
    await message.answer("✅ Оплата прошла успешно! Обязательно напишите @MrVudik, если еще не сделали этого.")
    
    # Уведомление админу
    user = message.from_user
    amount = message.successful_payment.total_amount
    await bot.send_message(
        ADMIN_ID, 
        f"💰 **Новая оплата!**\n"
        f"Юзер: @{user.username or 'нет юзернейма'}\n"
        f"ID: `{user.id}`\n"
        f"Сумма: {amount} ⭐",
        parse_mode="Markdown"
    )

if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))
