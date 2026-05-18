from aiogram import types
from aiogram.fsm.context import FSMContext
from db.database import get_user_by_telegram_id, get_user_orders
from keyboards.inline import back_button, main_keyboard
from config import CURRENCY_USD

async def balance_handler(call: types.CallbackQuery):
    """Show user balance"""
    user = get_user_by_telegram_id(call.from_user.id)
    
    text = f"""
💰 <b>رصيدك الحالي</b> 💰

━━━━━━━━━━━━━━━━━━━━
💰 <b>الرصيد:</b> {user['balance_usd']}{CURRENCY_USD}
📦 <b>عدد الطلبات:</b> {user['orders_count']}
💵 <b>إجمالي المشتريات:</b> {user['total_spent_usd']}{CURRENCY_USD}
━━━━━━━━━━━━━━━━━━━━

✨ يمكنك شحن رصيدك عبر /deposit
🛍️ أو شراء شدات من /shop
"""
    
    # ✅ تحقق إذا كانت الرسالة الحالية مختلفة قبل التعديل
    try:
        await call.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=main_keyboard(call.from_user.id, user['is_admin'])
        )
    except Exception as e:
        # إذا فشل التعديل، أرسل رسالة جديدة
        if "message is not modified" in str(e):
            await call.answer("💰 هذه هي رصيدك الحالي", show_alert=False)
        else:
            await call.message.answer(text, parse_mode="HTML", reply_markup=main_keyboard(call.from_user.id, user['is_admin']))
    
    await call.answer()

async def orders_handler(call: types.CallbackQuery):
    """Show user orders"""
    orders = get_user_orders(call.from_user.id, limit=10)
    
    if not orders:
        text = "📦 لم تقم بشراء أي شدات بعد.\n\n🛍️ يمكنك الشراء من /shop"
    else:
        text = "📦 <b>آخر طلباتك:</b>\n\n"
        for order in orders:
            status_emoji = "✅" if order['payment_status'] == 'completed' else "⏳"
            text += f"{status_emoji} <b>{order['order_number']}</b>\n"
            text += f"🎮 {order['skin_name']}\n"
            text += f"💰 {order['amount_usd']}{CURRENCY_USD}\n"
            text += f"💳 {order['payment_method']}\n"
            text += f"📅 {order['created_at'][:16]}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    try:
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button())
    except Exception:
        await call.message.answer(text, parse_mode="HTML", reply_markup=back_button())
    
    await call.answer()

async def transactions_handler(call: types.CallbackQuery):
    """Show user deposit requests"""
    from db.database import get_user_deposits
    deposits = get_user_deposits(call.from_user.id, limit=10)
    
    if not deposits:
        text = "📊 لا توجد طلبات إيداع سابقة."
    else:
        text = "📊 <b>طلبات الإيداع السابقة:</b>\n\n"
        for dep in deposits:
            status_emoji = "✅" if dep['payment_status'] == 'completed' else "⏳"
            text += f"{status_emoji} <b>{dep['deposit_number']}</b>\n"
            text += f"💰 {dep['amount_usd']}{CURRENCY_USD}\n"
            text += f"💳 {dep['payment_method']}\n"
            text += f"📅 {dep['created_at'][:16]}\n"
            text += "━━━━━━━━━━━━━━━━━━━━\n"
    
    try:
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button())
    except Exception:
        await call.message.answer(text, parse_mode="HTML", reply_markup=back_button())
    
    await call.answer()

async def support_handler(call: types.CallbackQuery):
    """Show support info"""
    text = """
💬 <b>الدعم الفني</b> 💬

━━━━━━━━━━━━━━━━━━━━
للاستفسارات أو المشاكل، يمكنك التواصل:

📞 <b>طرق التواصل:</b>
• 📱 تليجرام: @Ahmad_Shehade
• 📧 Email: support@pubgshop.com

📌 <b>معلومات مفيدة:</b>
• وقت الرد: من 10 صباحاً حتى 10 مساءً
• سيتم الرد عليك في أقرب وقت ممكن
• يرجى إرفاق رقم الطلب في حالة الاستفسار عنه
━━━━━━━━━━━━━━━━━━━━

✅ شكراً لثقتك بنا 💙
"""
    
    try:
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=back_button())
    except Exception:
        await call.message.answer(text, parse_mode="HTML", reply_markup=back_button())
    
    await call.answer()