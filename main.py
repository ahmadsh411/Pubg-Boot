import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.types import BotCommand, BotCommandScopeDefault
from middlewares.ban_middleware import BanMiddleware
from config import TOKEN, ADMIN_ID, CURRENCY_USD, CURRENCY_SYP
from db.database import (
    get_or_create_user, get_statistics, get_exchange_rate, 
    get_user_by_telegram_id, update_balance, 
    get_deposit_by_number, update_deposit_status
)
from handlers.start import start_handler
from handlers.admin import (
    AdminStates, admin_process_skin_name, admin_process_skin_price, 
    admin_process_skin_description, admin_process_balance_user, 
    admin_process_balance_amount, admin_process_broadcast, 
    admin_search_user_results, admin_process_reject_reason, 
    admin_add_skin_start, admin_edit_skin_start, admin_add_balance_start, 
    admin_broadcast_start, admin_settings_menu, admin_deposits_menu, 
    admin_exchange_rate_menu, admin_pending_deposits, admin_process_exchange_rate, 
    admin_all_users, admin_users_menu, admin_orders_menu, admin_pending_orders, 
    admin_completed_orders, admin_confirm_payment, admin_reject_order_prompt, 
    admin_search_user_prompt, open_admin_panel, admin_stats, back_to_main,
    show_user_details, ban_user_prompt, ban_user_with_reason, unban_user_action,
    show_banned_users, ban_custom_reason_prompt, process_ban_reason
)
from handlers.shop import ShopStates, shop_handler, show_category_skins, select_skin, process_player_id, confirm_purchase, cancel_purchase
from handlers.payment import DepositStates, deposit_handler, process_deposit_amount, select_deposit_payment, confirm_deposit, cancel_deposit, deposit_menu, process_proof_photo
from handlers.user import balance_handler, orders_handler, transactions_handler, support_handler
from keyboards.inline import main_keyboard, deposit_action_keyboard, reject_reason_keyboard
from middlewares import BanMiddleware

# Initialize bot and dispatcher
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
dp.message.middleware(BanMiddleware())
dp.callback_query.middleware(BanMiddleware())

# =========================
# SET PERSISTENT MENU (الأزرار الثابتة)
# =========================
async def set_commands():
    """Set persistent menu commands for all users"""
    commands = [
        BotCommand(command="start", description="🏠 الرئيسية"),
        BotCommand(command="menu", description="📋 القائمة الرئيسية"),
        BotCommand(command="shop", description="🛍️ المتجر"),
        BotCommand(command="balance", description="💰 رصيدي"),
        BotCommand(command="deposit", description="💳 شحن رصيد"),
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())

# =========================
# START COMMAND
# =========================
@dp.message(Command("start"))
async def start(message: types.Message):
    await start_handler(message)

@dp.message(Command("menu"))
async def menu(message: types.Message):
    user = get_or_create_user(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name or "",
        username=message.from_user.username or ""
    )
    
    rate = get_exchange_rate()
    
    text = f"""
🎮 <b>مرحباً بك في متجر شدات PUBG</b> 🎮

━━━━━━━━━━━━━━━━━━━━
👤 <b>الاسم:</b> {message.from_user.first_name}
💰 <b>رصيدك:</b> {user['balance_usd']} {CURRENCY_USD} / {user['balance_syp']:,.0f} {CURRENCY_SYP}
📦 <b>عدد طلباتك:</b> {user['orders_count']}
💱 <b>سعر الصرف:</b> 1{CURRENCY_USD} = {rate:,.0f}{CURRENCY_SYP}
━━━━━━━━━━━━━━━━━━━━

📋 <b>اختر الخدمة التي تريدها:</b>
"""
    await message.answer(
        text,
        reply_markup=main_keyboard(
            telegram_id=message.from_user.id,
            is_admin=user['is_admin']
        )
    )

@dp.message(Command("balance"))
async def balance_command(message: types.Message):
    user = get_or_create_user(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name
    )
    rate = get_exchange_rate()
    await message.answer(
        f"💰 <b>رصيدك الحالي</b>\n\n"
        f"🇺🇸 {CURRENCY_USD}: {user['balance_usd']}\n"
        f"🇸🇾 {CURRENCY_SYP}: {user['balance_syp']:,.0f}\n\n"
        f"💱 1{CURRENCY_USD} = {rate:,.0f}{CURRENCY_SYP}",
        parse_mode="HTML"
    )

@dp.message(Command("deposit"))
async def deposit_command(message: types.Message, state: FSMContext):
    await deposit_handler(message, state)

@dp.message(Command("shop"))
async def shop_command(message: types.Message, state: FSMContext):
    """Handle /shop command"""
    from db.database import get_categories_with_counts
    from keyboards.inline import shop_category_keyboard
    
    categories = get_categories_with_counts()
    has_skins = any(cat['count'] > 0 for cat in categories.values())
    
    if not has_skins:
        await message.answer(
            "🛍️ <b>المتجر</b>\n\n"
            "⚠️ <b>لا توجد شدات متاحة حالياً.</b>\n\n"
            "سيتم إضافة شدات جديدة قريباً.\n"
            "تابعنا ليصلك كل جديد! 🎮",
            parse_mode="HTML"
        )
        return
    
    text = "🛍️ <b>متجر شدات PUBG</b> 🛍️\n\n"
    text += "📌 <b>اختر الفئة المناسبة:</b>\n\n"
    
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=shop_category_keyboard(categories)
    )
    await state.set_state(ShopStates.selecting_skin)

# =========================
# CALLBACK ROUTER
# =========================
@dp.callback_query()
async def callbacks(call: types.CallbackQuery, state: FSMContext):
    data = call.data
    
    print(f"📌 Received callback: {data}")
    
    # ========== SHOP ==========
    if data == "shop":
        await shop_handler(call, state)
    elif data.startswith("category:"):
        await show_category_skins(call, state)
    elif data.startswith("buy:"):
        await select_skin(call, state)
    elif data == "confirm_purchase":
        await confirm_purchase(call, state)
    elif data == "cancel_purchase":
        await cancel_purchase(call, state)
    elif data == "back_to_shop":
        await shop_handler(call, state)
    elif data == "back_to_category":
        await show_category_skins(call, state)
    
    # ========== DEPOSIT ==========
    elif data.startswith("deposit:"):
        await select_deposit_payment(call, state)
    elif data == "confirm_deposit":
        await confirm_deposit(call, state)
    elif data == "cancel_deposit":
        await cancel_deposit(call, state)
    
    # ========== DEPOSIT APPROVAL ==========
    elif data.startswith("approve_deposit:"):
        deposit_number = data.split(":")[1]
        await approve_deposit_callback(call, deposit_number)
    
    elif data.startswith("reject_deposit:"):
        parts = data.split(":")
        deposit_number = parts[1]
        reason = parts[2] if len(parts) > 2 else None
        if reason:
            await reject_deposit_callback(call, deposit_number, reason)
        else:
            await call.message.answer(
                "❌ <b>اختر سبب الرفض:</b>",
                parse_mode="HTML",
                reply_markup=reject_reason_keyboard(deposit_number)
            )
            await call.answer()
            try:
                await call.message.delete()
            except Exception:
                pass
    
    elif data.startswith("back_to_deposit:"):
        deposit_number = data.split(":")[1]
        deposit = get_deposit_by_number(deposit_number)
        if deposit:
            user = get_user_by_telegram_id(deposit['telegram_id'])
            admin_text = f"""
💰 <b>طلب شحن جديد - يحتاج موافقتك!</b>

━━━━━━━━━━━━━━━━━━━━
👤 <b>المستخدم:</b> {user['first_name']} (@{user['username']})
🆔 <b>ID:</b> <code>{user['telegram_id']}</code>
💰 <b>المبلغ:</b> {deposit['amount_usd']}{CURRENCY_USD}
💳 <b>طريقة الدفع:</b> {deposit['payment_method']}
🆔 <b>رقم الطلب:</b> <code>{deposit_number}</code>
━━━━━━━━━━━━━━━━━━━━

📌 <b>اختر الإجراء المناسب:</b>
"""
            await call.message.answer(admin_text, parse_mode="HTML", reply_markup=deposit_action_keyboard(deposit_number))
            try:
                await call.message.delete()
            except Exception:
                pass
        await call.answer()
    
    # ========== USER FEATURES ==========
    elif data == "balance":
        await balance_handler(call)
    elif data == "orders":
        await orders_handler(call)
    elif data == "my_deposits":
        await transactions_handler(call)
    elif data == "support":
        await support_handler(call)
    elif data == "deposit":
        await deposit_menu(call, state)
    
    # ========== ADMIN PANEL ==========
    elif data == "admin_panel":
        await open_admin_panel(call)
    elif data == "admin_stats":
        await admin_stats(call)
    elif data == "admin_users":
        await admin_users_menu(call)
    elif data == "admin_all_users":
        await admin_all_users(call)
    elif data == "admin_search_user":
        await admin_search_user_prompt(call, state)
    elif data == "admin_orders":
        await admin_orders_menu(call)
    elif data == "admin_pending_orders":
        await admin_pending_orders(call)
    elif data == "admin_completed_orders":
        await admin_completed_orders(call)
    elif data.startswith("confirm_order_payment:"):
        await admin_confirm_payment(call)
    elif data.startswith("reject_order:"):
        await admin_reject_order_prompt(call, state)
    elif data == "admin_add_skin":
        await admin_add_skin_start(call, state)
    elif data == "admin_edit_skin":
        await admin_edit_skin_start(call, state)
    elif data == "admin_add_balance":
        await admin_add_balance_start(call, state)
    elif data == "admin_broadcast":
        await admin_broadcast_start(call, state)
    elif data == "admin_settings":
        await admin_settings_menu(call)
    elif data == "admin_deposits":
        await admin_deposits_menu(call)
    elif data == "admin_exchange_rate":
        await admin_exchange_rate_menu(call, state)
    elif data == "admin_pending_deposits":
        await admin_pending_deposits(call)
    
    # ========== BAN MANAGEMENT ==========
    elif data.startswith("user_details:"):
        await show_user_details(call)
    elif data.startswith("ban_user:"):
        await ban_user_prompt(call, state)
    elif data.startswith("unban_user:"):
        await unban_user_action(call)
    elif data.startswith("ban_reason:"):
        await ban_user_with_reason(call, state)
    elif data.startswith("ban_custom:"):
        await ban_custom_reason_prompt(call, state)
    elif data == "show_banned_users":
        await show_banned_users(call)
    
    # ========== NAVIGATION ==========
    elif data == "back_to_main":
        await back_to_main(call)
    else:
        print(f"⚠️ Unknown callback: {data}")

# =========================
# DEPOSIT APPROVAL CALLBACKS
# =========================
async def approve_deposit_callback(call: types.CallbackQuery, deposit_number: str):
    """Handle approve deposit from callback"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    deposit = get_deposit_by_number(deposit_number)
    
    if not deposit:
        await call.answer("❌ لم يتم العثور على الطلب", show_alert=True)
        return
    
    if deposit['payment_status'] != 'pending':
        await call.answer(f"⚠️ هذا الطلب تمت معالجته بالفعل", show_alert=True)
        return
    
    update_deposit_status(deposit_number, 'completed', 'تم الموافقة من قبل الأدمن')
    update_balance(deposit['user_id'], deposit['amount_usd'], 'usd', 'add')
    updated_user = get_user_by_telegram_id(deposit['telegram_id'])
    
    await call.message.answer(
        f"✅ <b>تم الموافقة على طلب الشحن!</b>\n\n"
        f"💰 <b>المبلغ:</b> {deposit['amount_usd']}{CURRENCY_USD}\n"
        f"👤 <b>المستخدم:</b> {deposit['first_name']}\n"
        f"🆔 <b>رقم الطلب:</b> <code>{deposit_number}</code>",
        parse_mode="HTML"
    )
    await call.answer()
    
    try:
        await call.message.delete()
    except Exception:
        pass
    
    try:
        await bot.send_message(
            deposit['telegram_id'],
            f"✅ <b>تم الموافقة على طلب الشحن الخاص بك!</b>\n\n"
            f"💰 <b>المبلغ:</b> {deposit['amount_usd']}{CURRENCY_USD}\n"
            f"💰 <b>الرصيد الجديد:</b> {updated_user['balance_usd']}{CURRENCY_USD}\n"
            f"🆔 <b>رقم الطلب:</b> <code>{deposit_number}</code>\n\n"
            f"شكراً لثقتك بنا! 🎮",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Error sending notification: {e}")

async def reject_deposit_callback(call: types.CallbackQuery, deposit_number: str, reason: str):
    """Handle reject deposit from callback"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    deposit = get_deposit_by_number(deposit_number)
    
    if not deposit:
        await call.answer("❌ لم يتم العثور على الطلب", show_alert=True)
        return
    
    if deposit['payment_status'] != 'pending':
        await call.answer(f"⚠️ هذا الطلب تمت معالجته بالفعل", show_alert=True)
        return
    
    update_deposit_status(deposit_number, 'rejected', f'تم الرفض: {reason}')
    
    await call.message.answer(
        f"❌ <b>تم رفض طلب الشحن!</b>\n\n"
        f"💰 <b>المبلغ:</b> {deposit['amount_usd']}{CURRENCY_USD}\n"
        f"👤 <b>المستخدم:</b> {deposit['first_name']}\n"
        f"📝 <b>السبب:</b> {reason}",
        parse_mode="HTML"
    )
    await call.answer()
    
    try:
        await call.message.delete()
    except Exception:
        pass
    
    try:
        await bot.send_message(
            deposit['telegram_id'],
            f"❌ <b>تم رفض طلب الشحن الخاص بك!</b>\n\n"
            f"💰 <b>المبلغ:</b> {deposit['amount_usd']}{CURRENCY_USD}\n"
            f"📝 <b>السبب:</b> {reason}\n"
            f"🆔 <b>رقم الطلب:</b> <code>{deposit_number}</code>\n\n"
            f"📞 للاستفسار: @Ahmad_Shehade",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Error sending notification: {e}")

# =========================
# MESSAGE HANDLERS
# =========================
@dp.message()
async def handle_messages(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    
    print(f"📩 رسالة مستلمة: {message.text}")
    print(f"📌 الحالة الحالية: {current_state}")
    
    # Handle shop states
    if current_state == ShopStates.entering_player_id.state:
        await process_player_id(message, state)
    
    # Handle deposit states
    elif current_state == DepositStates.entering_amount.state:
        await process_deposit_amount(message, state)
    
    # Handle proof photo
    elif message.photo and current_state == DepositStates.waiting_for_proof.state:
        await process_proof_photo(message, state)
    
    # Handle admin states - إضافة شدة
    elif current_state == AdminStates.waiting_for_skin_name.state:
        await admin_process_skin_name(message, state)
    elif current_state == AdminStates.waiting_for_skin_price.state:
        await admin_process_skin_price(message, state)
    
    # Handle admin states - شحن رصيد
    elif current_state == AdminStates.waiting_for_balance_user.state:
        await admin_process_balance_user(message, state)
    elif current_state == AdminStates.waiting_for_balance_amount.state:
        await admin_process_balance_amount(message, state)
    
    # Handle admin states - إشعار عام
    elif current_state == AdminStates.waiting_for_broadcast.state:
        await admin_process_broadcast(message, state)
    
    # Handle admin states - بحث
    elif current_state == AdminStates.waiting_for_search_user.state:
        await admin_search_user_results(message, state)
    
    # Handle admin states - رفض طلب
    elif current_state == AdminStates.waiting_for_reject_reason.state:
        await admin_process_reject_reason(message, state)
    
    # Handle admin states - سعر الصرف
    elif current_state == AdminStates.waiting_for_exchange_rate.state:
        await admin_process_exchange_rate(message, state)
    
    # Handle admin states - سبب الحظر المخصص
    elif current_state == AdminStates.waiting_for_ban_reason.state:
        await process_ban_reason(message, state)
    
    else:
        print(f"⚠️ لا توجد معالجة للحالة: {current_state}")

# =========================
# ADD BALANCE COMMAND
# =========================
@dp.message(Command("add_balance"))
async def add_balance_command(message: types.Message):
    """Handle /add_balance command for admin"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ هذا الأمر متاح فقط للأدمن.")
        return
    
    parts = message.text.split()
    
    if len(parts) < 3:
        await message.answer(
            "❌ <b>خطأ في الاستخدام!</b>\n\n"
            "الاستخدام الصحيح:\n"
            "<code>/add_balance user_id amount</code>\n\n"
            "مثال:\n"
            "<code>/add_balance 7453447854 5</code>",
            parse_mode="HTML"
        )
        return
    
    try:
        telegram_id = int(parts[1])
        amount = float(parts[2])
        
        user = get_user_by_telegram_id(telegram_id)
        
        if not user:
            await message.answer(f"❌ لم يتم العثور على مستخدم بهذا ID: {telegram_id}")
            return
        
        update_balance(user['id'], amount, 'usd', 'add')
        updated_user = get_user_by_telegram_id(telegram_id)
        
        await message.answer(
            f"✅ <b>تم شحن الرصيد بنجاح!</b>\n\n"
            f"👤 <b>المستخدم:</b> {user['first_name']}\n"
            f"💰 <b>المبلغ:</b> {amount}{CURRENCY_USD}\n"
            f"💰 <b>الرصيد الجديد:</b> {updated_user['balance_usd']}{CURRENCY_USD}",
            parse_mode="HTML"
        )
        
        try:
            await bot.send_message(
                telegram_id,
                f"💰 <b>تم شحن رصيدك!</b>\n\n"
                f"المبلغ: {amount}{CURRENCY_USD}\n"
                f"الرصيد الجديد: {updated_user['balance_usd']}{CURRENCY_USD}\n"
                f"شكراً لثقتك بنا 💙",
                parse_mode="HTML"
            )
        except Exception:
            pass
        
    except ValueError:
        await message.answer("❌ الرجاء إدخال ID المستخدم والمبلغ بشكل صحيح (أرقام).")
    except Exception as e:
        await message.answer(f"❌ حدث خطأ: {str(e)}")

# =========================
# RUN BOT
# =========================
async def main():
    # Set persistent menu commands
    await set_commands()
    
    print("🚀 PUBG Skins Bot is running...")
    print(f"👑 Admin ID: {ADMIN_ID}")
    print("Press Ctrl+C to stop")
    print("📌 Persistent menu (الأزرار الثابتة) تم تفعيلها")
    
    stats = get_statistics()
    print(f"📊 Total users: {stats['total_users']}")
    print(f"🛍️ Total skins: {stats['total_skins']}")
    print(f"💰 Total sales: {stats['total_sales_usd']} {CURRENCY_USD}")
    
    rate = get_exchange_rate()
    print(f"💱 Exchange rate: 1{CURRENCY_USD} = {rate:,.0f}{CURRENCY_SYP}")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())