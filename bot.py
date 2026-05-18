import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

from config import TOKEN

from handlers.start import start_handler

from handlers.admin import (
    open_admin,
    admin_stats,
    admin_users,
    admin_add_balance
)

from handlers.user import shop, balance


bot = Bot(token=TOKEN)
dp = Dispatcher()


# =========================
# START
# =========================
@dp.message(Command("start"))
async def start(message: types.Message):
    await start_handler(message)


# =========================
# CALLBACK ROUTER
# =========================
@dp.callback_query()
async def callbacks(call: types.CallbackQuery):

    data = call.data

    # -------------------------
    # ADMIN
    # -------------------------
    if data == "admin":
        await open_admin(call)

    elif data == "admin_stats":
        await admin_stats(call)

    elif data == "admin_users":
        await admin_users(call)

    elif data == "admin_add_balance":
        await admin_add_balance(call)


    # -------------------------
    # USER FEATURES
    # -------------------------
    elif data == "shop":
        await shop(call)

    elif data == "balance":
        await balance(call)

    elif data == "orders":
        await call.message.answer("📦 لا يوجد طلبات حالياً")

    elif data == "support":
        await call.message.answer("💬 الدعم: @Ahmad_Shehade")


    # =========================
    # ANSWER CALLBACK
    # =========================
    await call.answer()


# =========================
# RUN BOT
# =========================
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())