from aiogram import types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from db.database import get_user_by_telegram_id, get_payment_settings, create_deposit, update_deposit_proof
from keyboards.inline import payment_methods_keyboard, confirm_deposit_keyboard, deposit_action_keyboard
from config import CURRENCY_USD, ADMIN_ID

class DepositStates(StatesGroup):
    entering_amount = State()
    selecting_payment = State()
    waiting_for_proof = State()  # انتظار صورة الإشعار

async def deposit_handler(message: types.Message, state: FSMContext):
    """Handle /deposit command"""
    text = f"""
💰 <b>شحن الرصيد</b> 💰

يرجى إدخال المبلغ الذي تريد شحنه (بالدولار):

📌 <b>الحد الأدنى:</b> 5{CURRENCY_USD}
📌 <b>الحد الأقصى:</b> 500{CURRENCY_USD}
"""
    await message.answer(text, parse_mode="HTML")
    await state.set_state(DepositStates.entering_amount)

async def process_deposit_amount(message: types.Message, state: FSMContext):
    """Process deposit amount input"""
    try:
        amount = float(message.text.strip())
        
        if amount < 5:
            await message.answer(f"❌ الحد الأدنى للشحن هو 5{CURRENCY_USD}.\nالرجاء إدخال مبلغ صحيح:")
            return
        if amount > 500:
            await message.answer(f"❌ الحد الأقصى للشحن هو 500{CURRENCY_USD}.\nالرجاء إدخال مبلغ صحيح:")
            return
        
        await state.update_data(amount=amount)
        
        payment_methods = get_payment_settings()
        
        text = f"💰 <b>المبلغ المطلوب:</b> {amount}{CURRENCY_USD}\n\n💳 <b>اختر طريقة الدفع:</b>"
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=payment_methods_keyboard(payment_methods, prefix="deposit")
        )
        await state.set_state(DepositStates.selecting_payment)
        
    except ValueError:
        await message.answer("❌ الرجاء إدخال مبلغ صحيح (أرقام فقط):")

async def select_deposit_payment(call: types.CallbackQuery, state: FSMContext):
    """Select payment method for deposit"""
    method = call.data.split(":")[1]
    data = await state.get_data()
    amount = data.get('amount')
    
    payment_methods = get_payment_settings()
    payment_info = next((m for m in payment_methods if m['name'] == method), None)
    
    # Get payment instructions from config
    from config import PAYMENT_METHODS
    method_config = PAYMENT_METHODS.get(method, {})
    
    text = f"""
🔄 <b>طلب شحن جديد</b> 🔄

━━━━━━━━━━━━━━━━━━━━
💰 <b>المبلغ:</b> {amount}{CURRENCY_USD}
💳 <b>طريقة الدفع:</b> {payment_info['display_name']}
━━━━━━━━━━━━━━━━━━━━

📌 <b>معلومات التحويل:</b>
• {'الرمز الطويل' if method == 'sham_cash' else 'رقم الحساب'}: <code>{payment_info['number']}</code>
• اسم المستلم: {payment_info['owner']}

📌 <b>تعليمات الدفع:</b>
{method_config.get('instructions', 'قم بتحويل المبلغ ثم اضغط تم الدفع')}

━━━━━━━━━━━━━━━━━━━━
✅ <b>بعد التحويل، اضغط على زر "تم الدفع" وأرسل صورة الإشعار</b>
"""
    
    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=confirm_deposit_keyboard()
    )
    await call.answer()
    await state.update_data(amount=amount, payment_method=method)
    await state.set_state(DepositStates.waiting_for_proof)

async def process_proof_photo(message: types.Message, state: FSMContext):
    """Process proof photo from user"""
    data = await state.get_data()
    amount = data.get('amount')
    payment_method = data.get('payment_method')
    user = get_user_by_telegram_id(message.from_user.id)
    
    if not message.photo:
        await message.answer(
            "❌ <b>يرجى إرسال صورة الإشعار</b>\n\n"
            "الرجاء إرسال صورة توضح عملية التحويل.",
            parse_mode="HTML"
        )
        return
    
    # الحصول على أفضل جودة للصورة
    photo = message.photo[-1]
    file_id = photo.file_id
    
    # إنشاء طلب الإيداع مع الصورة
    deposit_number = create_deposit(user['id'], amount, payment_method)
    update_deposit_proof(deposit_number, file_id)
    
    text = f"""
✅ <b>تم استلام صورة الإشعار!</b>

━━━━━━━━━━━━━━━━━━━━
💰 <b>المبلغ:</b> {amount}{CURRENCY_USD}
💳 <b>طريقة الدفع:</b> {payment_method}
🆔 <b>رقم الطلب:</b> <code>{deposit_number}</code>
━━━━━━━━━━━━━━━━━━━━

📌 <b>سيتم مراجعة طلبك من قبل الإدارة</b>
• سيتم إشعارك فور اكتمال العملية

📞 للاستفسار: @Ahmad_Shehade
"""
    
    await message.answer(text, parse_mode="HTML")
    await state.clear()
    
    # إرسال إشعار للأدمن مع الصورة والأزرار
    admin_text = f"""
💰 <b>طلب شحن جديد - يحتاج موافقتك!</b>

━━━━━━━━━━━━━━━━━━━━
👤 <b>المستخدم:</b> {user['first_name']} (@{user['username']})
🆔 <b>ID:</b> <code>{user['telegram_id']}</code>
💰 <b>المبلغ:</b> {amount}{CURRENCY_USD}
💳 <b>طريقة الدفع:</b> {payment_method}
🆔 <b>رقم الطلب:</b> <code>{deposit_number}</code>
━━━━━━━━━━━━━━━━━━━━

📌 <b>إثبات الدفع:</b>
"""
    
    # إرسال الصورة مع الرسالة
    await message.bot.send_photo(
        ADMIN_ID,
        photo=file_id,
        caption=admin_text,
        parse_mode="HTML",
        reply_markup=deposit_action_keyboard(deposit_number)
    )

async def confirm_deposit(call: types.CallbackQuery, state: FSMContext):
    """User confirms they made the payment - now asks for photo"""
    data = await state.get_data()
    amount = data.get('amount')
    payment_method = data.get('payment_method')
    
    text = f"""
📸 <b>إرسال إثبات الدفع</b>

━━━━━━━━━━━━━━━━━━━━
💰 <b>المبلغ:</b> {amount}{CURRENCY_USD}
💳 <b>طريقة الدفع:</b> {payment_method}
━━━━━━━━━━━━━━━━━━━━

📌 <b>الرجاء إرسال صورة إشعار التحويل:</b>
• صورة توضح عملية التحويل
• يمكنك التقاط صورة من تطبيق البنك أو المحفظة
• سيتم مراجعة طلبك بعد إرسال الصورة
"""
    
    await call.message.edit_text(text, parse_mode="HTML")
    await call.answer()
    # الحالة تبقى waiting_for_proof

async def cancel_deposit(call: types.CallbackQuery, state: FSMContext):
    """Cancel deposit"""
    await call.message.edit_text("❌ تم إلغاء عملية الشحن.", parse_mode="HTML")
    await call.answer()
    await state.clear()

async def deposit_menu(call: types.CallbackQuery, state: FSMContext):
    """Show deposit menu from callback"""
    await deposit_handler(call.message, state)
    await call.answer()

def get_payment_name(payment_code: str) -> str:
    from config import PAYMENT_METHODS
    return PAYMENT_METHODS.get(payment_code, {}).get('name', payment_code)