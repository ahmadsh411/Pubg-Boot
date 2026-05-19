from aiogram import types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from db.database import (
    count_users, get_all_users, count_skins, get_statistics,
    update_balance, add_skin, get_skins, get_skin_by_id,
    update_skin, get_all_orders, get_order_by_number,
    confirm_order_payment, reject_order, get_user_by_telegram_id,
    search_users, get_payment_settings, update_payment_setting,
    get_pending_deposits, get_exchange_rate, update_exchange_rate,
    usd_to_syp
)
from keyboards.inline import (
    admin_panel_keyboard, admin_orders_keyboard, admin_users_keyboard, 
    admin_deposits_keyboard, back_button
)
from config import ADMIN_ID, CURRENCY_USD, CURRENCY_SYP
from states.admin_states import AdminStates  
from db.database import ban_user, unban_user, is_user_banned, get_banned_users
from keyboards.inline import admin_user_actions_keyboard, ban_reason_keyboard


# =========================
# MAIN ADMIN PANEL
# =========================

async def open_admin_panel(call: types.CallbackQuery):
    """Open admin panel"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    stats = get_statistics()
    rate = get_exchange_rate()
    
    text = f"""
👑 <b>لوحة تحكم الأدمن</b> 👑

━━━━━━━━━━━━━━━━━━━━
📊 <b>الإحصائيات:</b>
• 👥 المستخدمين: {stats['total_users']}
• 🛍️ الشدات: {stats['total_skins']}
• 📦 طلبات معلقة: {stats['pending_orders']}
• 💰 طلبات إيداع: {stats['pending_deposits']}
• ⚠️ شدات منخفضة: {stats['low_stock']}

💰 <b>المبيعات:</b>
• اليوم: {stats['today_sales']}{CURRENCY_USD}
• هذا الشهر: {stats['monthly_sales']}{CURRENCY_USD}
• الإجمالي: {stats['total_sales_usd']}{CURRENCY_USD}

💱 <b>سعر الصرف:</b>
• 1{CURRENCY_USD} = {rate:,.0f}{CURRENCY_SYP}
━━━━━━━━━━━━━━━━━━━━

📋 <b>اختر العملية:</b>
"""
    
    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=admin_panel_keyboard()
    )
    await call.answer()

async def admin_stats(call: types.CallbackQuery):
    """Show detailed statistics"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    stats = get_statistics()
    rate = get_exchange_rate()
    
    text = f"""
📊 <b>إحصائيات مفصلة</b> 📊

━━━━━━━━━━━━━━━━━━━━
👥 <b>المستخدمين:</b>
• الإجمالي: {stats['total_users']}
• النشطاء: {stats['active_users']}

🛍️ <b>الشدات:</b>
• المتاحة: {stats['total_skins']}
• منخفضة المخزون: {stats['low_stock']}

📦 <b>الطلبات:</b>
• معلقة: {stats['pending_orders']}
• مكتملة: {stats.get('total_orders', 0) - stats['pending_orders']}

💰 <b>المبيعات:</b>
• اليوم: {stats['today_sales']}{CURRENCY_USD}
• هذا الشهر: {stats['monthly_sales']}{CURRENCY_USD}
• الإجمالي: {stats['total_sales_usd']}{CURRENCY_USD}

💱 <b>سعر الصرف:</b>
• 1{CURRENCY_USD} = {rate:,.0f}{CURRENCY_SYP}
━━━━━━━━━━━━━━━━━━━━

✅ <b>الحالة:</b> البوت يعمل بشكل طبيعي
"""
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button("admin_panel"))
    await call.answer()

# =========================
# USERS MANAGEMENT
# =========================

async def admin_users_menu(call: types.CallbackQuery):
    """Show users management menu"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    users_count = count_users()
    
    text = f"""
👥 <b>إدارة المستخدمين</b> 👥

📊 إجمالي المستخدمين: {users_count}

📋 اختر الإجراء المطلوب:
"""
    
    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=admin_users_keyboard()
    )
    await call.answer()

async def admin_all_users(call: types.CallbackQuery):
    """Show all users list with action buttons"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    users = get_all_users(limit=20)
    
    if not users:
        text = "📋 لا يوجد مستخدمين بعد."
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button("admin_users"))
    else:
        text = "👥 <b>قائمة المستخدمين الأخيرين:</b>\n\n"
        keyboard = []
        
        for user in users:
            admin_tag = " 👑" if user['is_admin'] else ""
            is_banned = user.get('is_banned', False)
            banned_tag = " 🔨" if is_banned else ""
            
            text += f"👤 {user['first_name']}{admin_tag}{banned_tag}\n"
            text += f"🆔 <code>{user['telegram_id']}</code>\n"
            text += f"💰 {user['balance_usd']}{CURRENCY_USD}\n"
            text += f"📦 {user['orders_count']} طلب\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
            
            keyboard.append([
                types.InlineKeyboardButton(
                    text=f"⚙️ إدارة {user['first_name']}",
                    callback_data=f"user_details:{user['telegram_id']}"
                )
            ])
        
        keyboard.append([types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_users")])
        
        await call.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
        )
    await call.answer()

async def admin_search_user_prompt(call: types.CallbackQuery, state: FSMContext):
    """Prompt for user search query"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    await call.message.edit_text(
        "🔍 <b>بحث عن مستخدم</b>\n\nالرجاء إرسال ID أو يوزرنيم المستخدم:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_search_user)
    await call.answer()

async def admin_search_user_results(message: types.Message, state: FSMContext):
    """Show search results"""
    query = message.text.strip()
    users = search_users(query)
    
    if not users:
        await message.answer("❌ لم يتم العثور على مستخدمين.")
    else:
        text = f"🔍 <b>نتائج البحث عن '{query}':</b>\n\n"
        for user in users:
            admin_tag = " 👑" if user['is_admin'] else ""
            text += f"👤 {user['first_name']}{admin_tag}\n"
            text += f"🆔 <code>{user['telegram_id']}</code>\n"
            text += f"💰 {user['balance_usd']}{CURRENCY_USD}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
        
        await message.answer(text, parse_mode="HTML")
    
    await state.clear()


# =========================
# BAN MANAGEMENT
# =========================

async def show_user_details(call: types.CallbackQuery):
    """Show detailed user info with ban/unban options"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    telegram_id = int(call.data.split(":")[1])
    user = get_user_by_telegram_id(telegram_id)
    
    if not user:
        await call.message.edit_text("❌ لم يتم العثور على المستخدم.", parse_mode="HTML")
        return
    
    is_banned = is_user_banned(telegram_id)
    
    text = f"""
👤 <b>معلومات المستخدم</b>

━━━━━━━━━━━━━━━━━━━━
🆔 <b>ID:</b> <code>{user['telegram_id']}</code>
👤 <b>الاسم:</b> {user['first_name']}
📝 <b>المعرف:</b> @{user['username'] or 'لا يوجد'}
💰 <b>الرصيد:</b> {user['balance_usd']}{CURRENCY_USD}
📦 <b>الطلبات:</b> {user['orders_count']}
👑 <b>أدمن:</b> {'✅' if user['is_admin'] else '❌'}
🔒 <b>محظور:</b> {'✅' if is_banned else '❌'}
━━━━━━━━━━━━━━━━━━━━
"""
    
    # ✅ إضافة أزرار الحظر وفك الحظر
    if is_banned:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [
                types.InlineKeyboardButton(text="🔓 فك الحظر", callback_data=f"unban_user:{telegram_id}"),
                types.InlineKeyboardButton(text="💰 شحن رصيد", callback_data=f"admin_add_balance")
            ],
            [
                types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_users")
            ]
        ])
    else:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [
                types.InlineKeyboardButton(text="🔨 حظر", callback_data=f"ban_user:{telegram_id}"),
                types.InlineKeyboardButton(text="💰 شحن رصيد", callback_data=f"admin_add_balance")
            ],
            [
                types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_users")
            ]
        ])
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    await call.answer()
    

async def ban_user_prompt(call: types.CallbackQuery, state: FSMContext):
    """Show ban reason selection"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    telegram_id = int(call.data.split(":")[1])
    await state.update_data(ban_telegram_id=telegram_id)
    
    await call.message.edit_text(
        f"🔨 <b>حظر المستخدم</b>\n\nاختر سبب الحظر:",
        parse_mode="HTML",
        reply_markup=ban_reason_keyboard(telegram_id)
    )
    await call.answer()

async def ban_user_with_reason(call: types.CallbackQuery, state: FSMContext):
    """Ban user with selected reason"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    parts = call.data.split(":")
    telegram_id = int(parts[1])
    reason = parts[2] if len(parts) > 2 else "لم يتم تحديد سبب"
    
    user = get_user_by_telegram_id(telegram_id)
    if not user:
        await call.message.edit_text("❌ لم يتم العثور على المستخدم.", parse_mode="HTML")
        return
    
    if ban_user(telegram_id, reason):
        await call.message.edit_text(
            f"✅ <b>تم حظر المستخدم بنجاح!</b>\n\n"
            f"👤 <b>المستخدم:</b> {user['first_name']}\n"
            f"🆔 <b>ID:</b> <code>{telegram_id}</code>\n"
            f"📝 <b>السبب:</b> {reason}",
            parse_mode="HTML"
        )
        
        # ✅ إرسال إشعار للمستخدم المحظور مع إنهاء أي جلسة نشطة
        try:
            await call.bot.send_message(
                telegram_id,
                f"🔨 <b>تم حظر حسابك في البوت!</b>\n\n"
                f"📝 <b>السبب:</b> {reason}\n\n"
                f"📞 للاستفسار: @Ahmad_Shehade\n\n"
                f"⚠️ لن تتمكن من استخدام البوت بعد الآن.",
                parse_mode="HTML"
            )
        except Exception:
            pass
    else:
        await call.message.edit_text("❌ فشل في حظر المستخدم.", parse_mode="HTML")
    
    await call.answer()
    await state.clear()

async def unban_user_action(call: types.CallbackQuery):
    """Unban user"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    telegram_id = int(call.data.split(":")[1])
    user = get_user_by_telegram_id(telegram_id)
    
    if not user:
        await call.message.edit_text("❌ لم يتم العثور على المستخدم.", parse_mode="HTML")
        return
    
    if unban_user(telegram_id):
        await call.message.edit_text(
            f"✅ <b>تم فك الحظر عن المستخدم!</b>\n\n"
            f"👤 <b>المستخدم:</b> {user['first_name']}\n"
            f"🆔 <b>ID:</b> <code>{telegram_id}</code>",
            parse_mode="HTML"
        )
        
        # ✅ إرسال إشعار للمستخدم بأن الحظر تم فكه
        try:
            await call.bot.send_message(
                telegram_id,
                f"🔓 <b>تم فك الحظر عن حسابك في البوت!</b>\n\n"
                f"🎮 مرحباً بك مجدداً، يمكنك استخدام البوت كالمعتاد.\n"
                f"📞 للاستفسار: @Ahmad_Shehade",
                parse_mode="HTML"
            )
        except Exception:
            pass
    else:
        await call.message.edit_text("❌ فشل في فك الحظر.", parse_mode="HTML")
    
    await call.answer()
    
async def show_banned_users(call: types.CallbackQuery):
    """Show list of banned users"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    banned_users = get_banned_users(limit=30)
    
    if not banned_users:
        text = "📋 لا يوجد مستخدمين محظورين حالياً."
    else:
        text = "🔨 <b>قائمة المستخدمين المحظورين</b> 🔨\n\n"
        for user in banned_users:
            text += f"👤 {user['first_name']} (@{user['username'] or 'لا يوجد'})\n"
            text += f"🆔 <code>{user['telegram_id']}</code>\n"
            text += f"📝 <b>السبب:</b> {user['reason'] or 'غير محدد'}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button("admin_users"))
    await call.answer()

async def ban_custom_reason_prompt(call: types.CallbackQuery, state: FSMContext):
    """Prompt for custom ban reason"""
    if call.from_user.id != ADMIN_ID:
        await call.answer("❌ ليس لديك صلاحية", show_alert=True)
        return
    
    telegram_id = int(call.data.split(":")[1])
    await state.update_data(ban_telegram_id=telegram_id)
    
    await call.message.edit_text(
        f"✏️ <b>حظر مستخدم - سبب مخصص</b>\n\n"
        f"الرجاء إرسال سبب الحظر:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_ban_reason)
    await call.answer()

async def process_ban_reason(message: types.Message, state: FSMContext):
    """Process custom ban reason and ban user"""
    reason = message.text.strip()
    data = await state.get_data()
    telegram_id = data.get('ban_telegram_id')
    
    if not reason:
        await message.answer("❌ الرجاء إدخال سبب الحظر:")
        return
    
    user = get_user_by_telegram_id(telegram_id)
    if not user:
        await message.answer("❌ لم يتم العثور على المستخدم.")
        await state.clear()
        return
    
    if ban_user(telegram_id, reason):
        await message.answer(
            f"✅ <b>تم حظر المستخدم بنجاح!</b>\n\n"
            f"👤 <b>المستخدم:</b> {user['first_name']}\n"
            f"🆔 <b>ID:</b> <code>{telegram_id}</code>\n"
            f"📝 <b>السبب:</b> {reason}",
            parse_mode="HTML"
        )
        
        # إرسال إشعار للمستخدم المحظور
        try:
            await message.bot.send_message(
                telegram_id,
                f"🔨 <b>تم حظر حسابك في البوت!</b>\n\n"
                f"📝 <b>السبب:</b> {reason}\n\n"
                f"📞 للاستفسار: @Ahmad_Shehade",
                parse_mode="HTML"
            )
        except Exception:
            pass
    else:
        await message.answer("❌ فشل في حظر المستخدم.", parse_mode="HTML")
    
    await state.clear()    

# =========================
# ORDERS MANAGEMENT
# =========================

async def admin_orders_menu(call: types.CallbackQuery):
    """Show orders management menu"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    text = "📦 <b>إدارة الطلبات</b>\n\nاختر الإجراء المطلوب:"
    
    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=admin_orders_keyboard()
    )
    await call.answer()

async def admin_pending_orders(call: types.CallbackQuery):
    """Show pending orders"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    orders = get_all_orders(status='pending')
    
    if not orders:
        text = "✅ لا يوجد طلبات معلقة حالياً."
    else:
        text = f"⏳ <b>الطلبات المعلقة ({len(orders)})</b>\n\n"
        for order in orders[:10]:
            text += f"📦 <b>{order['order_number']}</b>\n"
            text += f"👤 {order['user_name']} (@{order['username']})\n"
            text += f"🎮 {order['skin_name']}\n"
            text += f"💰 {order['amount_usd']}{CURRENCY_USD}\n"
            text += f"💳 {order['payment_method']}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button("admin_orders"))
    await call.answer()

async def admin_completed_orders(call: types.CallbackQuery):
    """Show completed orders"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    orders = get_all_orders(status='completed')
    
    if not orders:
        text = "📋 لا يوجد طلبات مكتملة بعد."
    else:
        text = f"✅ <b>الطلبات المكتملة ({len(orders)})</b>\n\n"
        for order in orders[:10]:
            text += f"📦 {order['order_number']}\n"
            text += f"👤 {order['user_name']}\n"
            text += f"🎮 {order['skin_name']}\n"
            text += f"💰 {order['amount_usd']}{CURRENCY_USD}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button("admin_orders"))
    await call.answer()

async def admin_confirm_payment(call: types.CallbackQuery):
    """Confirm order payment"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    order_number = call.data.split(":")[1]
    result = confirm_order_payment(order_number, ADMIN_ID)
    
    if result:
        order = get_order_by_number(order_number)
        if order:
            try:
                await call.bot.send_message(
                    order['telegram_id'],
                    f"✅ <b>تم تأكيد طلبك #{order_number}</b>\n\n"
                    f"🎮 <b>الشدة:</b> {order['skin_name']}\n"
                    f"💰 <b>المبلغ:</b> {order['amount_usd']}{CURRENCY_USD}\n"
                    f"🎯 <b>Player ID:</b> {order['player_id']}\n\n"
                    f"🎁 تم إرسال الشدة إلى حسابك في PUBG.",
                    parse_mode="HTML"
                )
            except Exception:
                pass
        
        await call.message.edit_text(f"✅ تم تأكيد الطلب {order_number} بنجاح!")
    else:
        await call.message.edit_text(f"❌ فشل في تأكيد الطلب {order_number}")
    
    await call.answer()

async def admin_reject_order_prompt(call: types.CallbackQuery, state: FSMContext):
    """Prompt for rejection reason"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    order_number = call.data.split(":")[1]
    await state.update_data(reject_order_number=order_number)
    await call.message.edit_text(f"❌ <b>رفض الطلب {order_number}</b>\n\nالرجاء إرسال سبب الرفض:", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_reject_reason)
    await call.answer()

async def admin_process_reject_reason(message: types.Message, state: FSMContext):
    """Process rejection reason and reject order"""
    reason = message.text
    data = await state.get_data()
    order_number = data['reject_order_number']
    
    result = reject_order(order_number, reason, ADMIN_ID)
    
    if result:
        order = get_order_by_number(order_number)
        if order:
            try:
                await message.bot.send_message(
                    order['telegram_id'],
                    f"❌ <b>تم رفض طلبك #{order_number}</b>\n\n"
                    f"📝 <b>السبب:</b> {reason}\n\n"
                    f"📞 للاستفسار: @Ahmad_Shehade",
                    parse_mode="HTML"
                )
            except Exception:
                pass
        
        await message.answer(f"✅ تم رفض الطلب {order_number}")
    else:
        await message.answer(f"❌ فشل في رفض الطلب {order_number}")
    
    await state.clear()

# =========================
# DEPOSITS MANAGEMENT
# =========================

async def admin_deposits_menu(call: types.CallbackQuery):
    """Show deposits menu"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    from db.database import get_pending_deposits
    deposits = get_pending_deposits()
    
    if not deposits:
        text = "💰 لا يوجد طلبات إيداع معلقة حالياً."
    else:
        text = f"💰 <b>طلبات الإيداع المعلقة ({len(deposits)})</b>\n\n"
        for dep in deposits:
            text += f"📦 <b>{dep['deposit_number']}</b>\n"
            text += f"👤 {dep['user_name']} (@{dep['username']})\n"
            text += f"💰 {dep['amount_usd']}{CURRENCY_USD}\n"
            text += f"💳 {dep['payment_method']}\n"
            text += f"📅 {dep['created_at'][:16]}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=admin_deposits_keyboard())
    await call.answer()

async def admin_pending_deposits(call: types.CallbackQuery):
    """Show pending deposits for admin"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    from db.database import get_pending_deposits
    deposits = get_pending_deposits()
    
    if not deposits:
        text = "💰 لا يوجد طلبات إيداع معلقة حالياً."
    else:
        text = f"💰 <b>طلبات الإيداع المعلقة ({len(deposits)})</b>\n\n"
        for dep in deposits:
            text += f"📦 <b>{dep['deposit_number']}</b>\n"
            text += f"👤 {dep['user_name']} (@{dep['username']})\n"
            text += f"💰 {dep['amount_usd']}{CURRENCY_USD}\n"
            text += f"💳 {dep['payment_method']}\n"
            text += f"📅 {dep['created_at'][:16]}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=admin_deposits_keyboard())
    await call.answer()

# =========================
# EXCHANGE RATE MANAGEMENT
# =========================

async def admin_exchange_rate_menu(call: types.CallbackQuery, state: FSMContext):
    """Show and allow update exchange rate"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    rate = get_exchange_rate()
    
    text = f"""
💱 <b>إعدادات سعر الصرف</b> 💱

━━━━━━━━━━━━━━━━━━━━
🇺🇸 1 دولار أمريكي = {rate:,.0f} 🇸🇾 ليرة سورية
━━━━━━━━━━━━━━━━━━━━

📌 <b>ملاحظة:</b>
• هذا السعر يستخدم لتحويل الأسعار بين العملات
• يتم تحديث جميع أسعار الشدات تلقائياً

✏️ لتغيير السعر، الرجاء إرسال السعر الجديد:
"""
    
    await call.message.edit_text(text, parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_exchange_rate)
    await call.answer()

async def admin_process_exchange_rate(message: types.Message, state: FSMContext):
    """Process new exchange rate"""
    try:
        new_rate = float(message.text.strip())
        if new_rate <= 0:
            await message.answer("❌ الرجاء إدخال سعر صرف صحيح (أكبر من 0):")
            return
        
        update_exchange_rate(new_rate, ADMIN_ID)
        
        await message.answer(
            f"✅ <b>تم تحديث سعر الصرف بنجاح!</b>\n\n"
            f"🇺🇸 1 دولار أمريكي = {new_rate:,.0f} 🇸🇾 ليرة سورية",
            parse_mode="HTML"
        )
        await state.clear()
        
    except ValueError:
        await message.answer("❌ الرجاء إدخال رقم صحيح لسعر الصرف:")

# =========================
# SKINS MANAGEMENT
# =========================

async def admin_add_skin_start(call: types.CallbackQuery, state: FSMContext):
    """Start adding skin process - simplified"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    await call.message.edit_text(
        "➕ <b>إضافة شدة جديدة</b>\n\n"
        "الرجاء إرسال اسم الشدة:\n"
        "📝 مثال: M416 Glacier",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_skin_name)
    await call.answer()

async def admin_process_skin_name(message: types.Message, state: FSMContext):
    """Process skin name input"""
    await state.update_data(skin_name=message.text.strip())
    await message.answer(
        "💰 <b>الرجاء إرسال سعر الشدة (بالدولار):</b>\n\n"
        "📝 مثال: 10\n"
        "📝 مثال: 15.5",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_skin_price)

async def admin_process_skin_price(message: types.Message, state: FSMContext):
    """Process skin price input and save skin"""
    try:
        price = float(message.text.strip())
        if price <= 0:
            await message.answer("❌ الرجاء إدخال سعر صحيح (أكبر من 0):")
            return
        
        data = await state.get_data()
        skin_name = data['skin_name']
        
        # حفظ الشدة بدون مخزون (stock = -1 يعني غير محدود)
        from db.database import add_skin
        skin_id = add_skin(
            name=skin_name,
            price_usd=price,
            stock=-1,  # -1 يعني غير محدود
            description="",
            image_url=None,
            category="weapon",
            rarity="common"
        )
        
        if skin_id:
            await message.answer(
                f"✅ <b>تم إضافة الشدة بنجاح!</b>\n\n"
                f"🏷️ <b>الاسم:</b> {skin_name}\n"
                f"💰 <b>السعر:</b> {price}{CURRENCY_USD}\n"
                f"📦 <b>المخزون:</b> غير محدود\n\n"
                f"🆔 <b>ID:</b> {skin_id}",
                parse_mode="HTML"
            )
        else:
            await message.answer(
                "❌ <b>فشل في إضافة الشدة!</b>\n\n"
                "الرجاء التأكد من صحة البيانات والمحاولة مرة أخرى.",
                parse_mode="HTML"
            )
        
        await state.clear()
        
    except ValueError:
        await message.answer("❌ الرجاء إدخال سعر صحيح (أرقام):")
        



async def admin_process_skin_description(message: types.Message, state: FSMContext):
    """Process skin description and save skin"""
    try:
        description = message.text.strip()
        if description.lower() == 'تخطي':
            description = ""
        
        data = await state.get_data()
        
        skin_id = add_skin(
            name=data['skin_name'],
            price_usd=float(data['skin_price']),
            stock=int(data['skin_stock']),
            description=description,
            image_url=data.get('skin_image'),
            category="weapon"
        )
        
        if skin_id and skin_id > 0:
            await message.answer(
                f"✅ <b>تم إضافة الشدة بنجاح!</b>\n\n"
                f"🏷️ <b>الاسم:</b> {data['skin_name']}\n"
                f"💰 <b>السعر:</b> {data['skin_price']}{CURRENCY_USD}\n"
                f"📦 <b>المخزون:</b> {data['skin_stock']}\n"
                f"🆔 <b>ID:</b> {skin_id}",
                parse_mode="HTML"
            )
        else:
            await message.answer(
                "❌ <b>فشل في إضافة الشدة!</b>\n\n"
                "الرجاء التأكد من صحة البيانات والمحاولة مرة أخرى.",
                parse_mode="HTML"
            )
        
        await state.clear()
        
    except Exception as e:
        print(f"❌ خطأ في إضافة الشدة: {e}")
        await message.answer(
            f"❌ <b>حدث خطأ!</b>\n\n"
            f"الخطأ: {str(e)}\n\n"
            f"الرجاء المحاولة مرة أخرى.",
            parse_mode="HTML"
        )
        await state.clear()

async def admin_edit_skin_start(call: types.CallbackQuery, state: FSMContext):
    """Start edit skin process"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    skins = get_skins(active_only=False)
    if not skins:
        await call.message.edit_text("📋 لا يوجد شدات للتعديل.")
        await call.answer()
        return
    
    text = "✏️ <b>تعديل شدة</b>\n\nالرجاء إرسال ID الشدة التي تريد تعديلها:\n\n"
    for skin in skins[:10]:
        text += f"🆔 {skin['id']} - {skin['name']} - {skin['price_usd']}{CURRENCY_USD}\n"
    
    await call.message.edit_text(text, parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_edit_skin_id)
    await call.answer()

# =========================
# BALANCE MANAGEMENT
# =========================

async def admin_add_balance_start(call: types.CallbackQuery, state: FSMContext):
    """Start add balance process"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    await call.message.edit_text(
        "💰 <b>شحن رصيد مستخدم</b>\n\nالرجاء إرسال ID تليجرام المستخدم:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_balance_user)
    await call.answer()

async def admin_process_balance_user(message: types.Message, state: FSMContext):
    """Process user ID input for balance"""
    try:
        telegram_id = int(message.text.strip())
        user = get_user_by_telegram_id(telegram_id)
        
        if not user:
            await message.answer("❌ لم يتم العثور على مستخدم بهذا ID.")
            await state.clear()
            return
        
        await state.update_data(balance_user_id=telegram_id, balance_user_name=user['first_name'])
        await message.answer(f"👤 <b>المستخدم:</b> {user['first_name']}\n💰 الرجاء إرسال المبلغ الذي تريد شحنه (بالدولار):", parse_mode="HTML")
        await state.set_state(AdminStates.waiting_for_balance_amount)
        
    except ValueError:
        await message.answer("❌ الرجاء إدخال ID صحيح (أرقام فقط):")

async def admin_process_balance_amount(message: types.Message, state: FSMContext):
    """Process balance amount input"""
    try:
        amount = float(message.text.strip())
        if amount <= 0:
            await message.answer("❌ الرجاء إدخال مبلغ صحيح (أكبر من 0):")
            return
        
        data = await state.get_data()
        telegram_id = data['balance_user_id']
        
        user = get_user_by_telegram_id(telegram_id)
        update_balance(user['id'], amount, 'usd', 'add')
        
        try:
            await message.bot.send_message(
                telegram_id,
                f"💰 <b>تم شحن رصيدك!</b>\n\n"
                f"المبلغ: {amount}{CURRENCY_USD}\n"
                f"الرصيد الجديد: {user['balance_usd'] + amount}{CURRENCY_USD}\n"
                f"شكراً لثقتك بنا 💙",
                parse_mode="HTML"
            )
        except Exception:
            pass
        
        await message.answer(
            f"✅ <b>تم شحن الرصيد بنجاح!</b>\n\n"
            f"👤 <b>المستخدم:</b> {data['balance_user_name']}\n"
            f"💰 <b>المبلغ:</b> {amount}{CURRENCY_USD}\n"
            f"💰 <b>الرصيد الجديد:</b> {user['balance_usd'] + amount}{CURRENCY_USD}",
            parse_mode="HTML"
        )
        await state.clear()
        
    except ValueError:
        await message.answer("❌ الرجاء إدخال مبلغ صحيح (أرقام فقط):")

# =========================
# BROADCAST
# =========================

async def admin_broadcast_start(call: types.CallbackQuery, state: FSMContext):
    """Start broadcast message"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    await call.message.edit_text(
        "📢 <b>إشعار عام</b>\n\nالرجاء إرسال الرسالة التي تريد نشرها لجميع المستخدمين:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_broadcast)
    await call.answer()

async def admin_process_broadcast(message: types.Message, state: FSMContext):
    """Process and send broadcast message"""
    broadcast_text = message.text
    users = get_all_users(limit=1000)
    
    success_count = 0
    fail_count = 0
    
    status_msg = await message.answer("⏳ جاري إرسال الإشعار...")
    
    for user in users:
        try:
            await message.bot.send_message(user['telegram_id'], broadcast_text, parse_mode="HTML")
            success_count += 1
        except Exception:
            fail_count += 1
    
    await status_msg.edit_text(
        f"✅ <b>تم إرسال الإشعار!</b>\n\n"
        f"📨 <b>تم الإرسال:</b> {success_count}\n"
        f"❌ <b>فشل:</b> {fail_count}\n"
        f"👥 <b>إجمالي المستخدمين:</b> {len(users)}",
        parse_mode="HTML"
    )
    await state.clear()

# =========================
# SETTINGS
# =========================

async def admin_settings_menu(call: types.CallbackQuery):
    """Show settings menu"""
    if call.from_user.id != ADMIN_ID:
        await call.answer()
        return
    
    from db.database import get_exchange_rate
    rate = get_exchange_rate()
    
    text = f"""
⚙️ <b>إعدادات البوت</b> ⚙️

━━━━━━━━━━━━━━━━━━━━
💱 <b>سعر الصرف الحالي:</b>
1{CURRENCY_USD} = {rate:,.0f}{CURRENCY_SYP}

📌 <b>الإعدادات المتاحة:</b>
• اضغط على زر 💱 سعر الصرف لتحديث السعر
━━━━━━━━━━━━━━━━━━━━
"""
    
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button("admin_panel"))
    await call.answer()
# =========================
# NAVIGATION
# =========================

async def back_to_main(call: types.CallbackQuery):
    """Return to main menu"""
    from handlers.start import start_handler
    await start_handler(call.message)
    await call.answer()