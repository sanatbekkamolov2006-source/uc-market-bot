import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# Bot token
TOKEN = "8565665760:AAE8Lphwv3SO8-7CKCjMjv02jHgufUPicu4"

# Admin ID (will be set via /setadmin)
ADMIN_ID = None

# Prices (Midasbuy + 5% markup, rounded)
UC_PACKAGES = [
    {"name": "60 UC", "price": 12100, "uc": 60},
    {"name": "325 UC", "price": 60400, "uc": 325},
    {"name": "660 UC", "price": 120800, "uc": 660},
    {"name": "1800 UC", "price": 301900, "uc": 1800},
    {"name": "3850 UC", "price": 603800, "uc": 3850},
    {"name": "8100 UC", "price": 1207500, "uc": 8100},
]

# States
class OrderState(StatesGroup):
    selecting_package = State()
    entering_id = State()
    confirming_payment = State()

# Initialize bot and dispatcher
bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🛒 UC Sotib Olish", callback_data="buy_uc"))
    builder.row(types.InlineKeyboardButton(text="ℹ️ Ma'lumot", callback_data="info"))
    
    await message.answer(
        f"Assalomu alaykum, {message.from_user.full_name}!\n"
        "UC Market botiga xush kelibsiz. Bu yerda siz PUBG Mobile UC'larini "
        "eng hamyonbop narxlarda sotib olishingiz mumkin.",
        reply_markup=builder.as_markup()
    )

@dp.message(Command("setadmin"))
async def set_admin(message: types.Message):
    global ADMIN_ID
    ADMIN_ID = message.from_user.id
    await message.answer(f"Siz admin qilib tayinlandingiz! ID: {ADMIN_ID}")

@dp.callback_query(F.data == "buy_uc")
async def buy_uc_handler(callback: types.CallbackQuery, state: FSMContext):
    builder = InlineKeyboardBuilder()
    for i, pkg in enumerate(UC_PACKAGES):
        builder.row(types.InlineKeyboardButton(
            text=f"{pkg['name']} - {pkg['price']:,} UZS", 
            callback_data=f"pkg_{i}"
        ))
    builder.row(types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_start"))
    
    await callback.message.edit_text(
        "Kerakli UC paketini tanlang:",
        reply_markup=builder.as_markup()
    )
    await state.set_state(OrderState.selecting_package)

@dp.callback_query(F.data.startswith("pkg_"))
async def package_selected(callback: types.CallbackQuery, state: FSMContext):
    pkg_index = int(callback.data.split("_")[1])
    package = UC_PACKAGES[pkg_index]
    await state.update_data(selected_package=package)
    
    await callback.message.edit_text(
        f"Siz tanladingiz: {package['name']}\n"
        f"Narxi: {package['price']:,} UZS\n\n"
        "Iltimos, PUBG Mobile Player ID'ingizni kiriting:"
    )
    await state.set_state(OrderState.entering_id)

@dp.message(OrderState.entering_id)
async def id_entered(message: types.Message, state: FSMContext):
    player_id = message.text
    if not player_id.isdigit():
        await message.answer("ID faqat raqamlardan iborat bo'lishi kerak. Qayta kiriting:")
        return
    
    await state.update_data(player_id=player_id)
    data = await state.get_data()
    package = data['selected_package']
    
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="✅ To'lov qildim", callback_data="paid"))
    builder.row(types.InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel"))
    
    await message.answer(
        f"Buyurtma tafsilotlari:\n"
        f"Paket: {package['name']}\n"
        f"ID: {player_id}\n"
        f"To'lov summasi: {package['price']:,} UZS\n\n"
        "To'lovni amalga oshiring va 'To'lov qildim' tugmasini bosing.\n"
        "(To'lov rekvizitlarini admin bilan kelishib oling yoki bu yerga karta raqamingizni qo'shishingiz mumkin)",
        reply_markup=builder.as_markup()
    )
    await state.set_state(OrderState.confirming_payment)

@dp.callback_query(F.data == "paid")
async def payment_confirmed(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    package = data['selected_package']
    player_id = data['player_id']
    user = callback.from_user
    
    # Notify Admin
    if ADMIN_ID:
        try:
            await bot.send_message(
                ADMIN_ID,
                f"🆕 Yangi buyurtma!\n\n"
                f"Foydalanuvchi: {user.full_name} (@{user.username})\n"
                f"Paket: {package['name']}\n"
                f"Player ID: {player_id}\n"
                f"Summa: {package['price']:,} UZS"
            )
        except Exception as e:
            logging.error(f"Admin xabar yuborishda xato: {e}")
    
    await callback.message.edit_text(
        "Rahmat! Buyurtmangiz qabul qilindi. Admin tez orada uni tekshirib, UC'larni yuboradi."
    )
    await state.clear()

@dp.callback_query(F.data == "cancel")
async def cancel_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Buyurtma bekor qilindi.")
    await start_handler(callback.message)

@dp.callback_query(F.data == "info")
async def info_handler(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "Bu bot orqali siz PUBG Mobile UC'larini xarid qilishingiz mumkin.\n"
        "Barcha narxlar Midasbuy rasmiy narxlariga asoslangan.\n\n"
        "Savollar bo'lsa, adminga murojaat qiling.",
        reply_markup=InlineKeyboardBuilder().row(
            types.InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_start")
        ).as_markup()
    )

@dp.callback_query(F.data == "back_to_start")
async def back_to_start(callback: types.CallbackQuery):
    await start_handler(callback.message)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
