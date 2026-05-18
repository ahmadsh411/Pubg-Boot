from aiogram import types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from db.database import (
    get_skins, get_skin_by_id, get_user_by_telegram_id,
    create_order, update_skin_stock, update_balance
)
from keyboards.inline import shop_category_keyboard, shop_skins_keyboard, confirm_purchase_keyboard
from config import CURRENCY_USD

class ShopStates(StatesGroup):
    selecting_skin = State()
    entering_player_id = State()
    confirming_order = State()

# مخزن مؤقت لبيانات الشراء
purchase_data = {}

async def shop_handler(call: types.CallbackQuery, state: FSMContext):
    """Show shop with categories"""
    from db.database import get_categories_with_counts
    
    categories = get_categories_with_counts()
    has_skins = any(cat['count'] > 0 for cat in categories.values())
    
    if not has_skins:
        await call.message.edit_text(
            "🛍️ <b>المتجر</b>\n\n"
            "⚠️ <b>لا توجد شدات متاحة حالياً.</b>\n\n"
            "سيتم إضافة شدات جديدة قريباً.\n"
            "تابعنا ليصلك كل جديد! 🎮",
            parse_mode="HTML"
        )
        await call.answer()
        return
    
    text = "🛍️ <b>متجر شدات PUBG</b> 🛍️\n\n"
    text += "📌 <b>اختر الفئة المناسبة:</b>\n\n"
    
    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=shop_category_keyboard(categories)
    )
    await call.answer()
    await state.set_state(ShopStates.selecting_skin)

async def show_category_skins(call: types.CallbackQuery, state: FSMContext):
    """Show skins in selected category"""
    if not call.data.startswith("category:"):
        await call.answer("⚠️ حدث خطأ، يرجى المحاولة مرة أخرى.")
        return
    
    category = call.data.split(":")[1]
    skins = get_skins(category=category, active_only=True)
    
    if not skins:
        await call.answer("⚠️ لا توجد شدات في هذه الفئة حالياً!", show_alert=True)
        return
    
    text = f"🛍️ <b>{get_category_name(category)}</b>\n\n"
    text += "📌 <b>اختر الشدة التي تريد شراءها:</b>\n"
    
    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=shop_skins_keyboard(skins, category)
    )
    await call.answer()
    await state.update_data(selected_category=category)
    
async def select_skin(call: types.CallbackQuery, state: FSMContext):
    """Select a skin to buy"""
    if not call.data.startswith("buy:"):
        await call.answer("⚠️ حدث خطأ، يرجى المحاولة مرة أخرى.")
        return
    
    skin_id = int(call.data.split(":")[1])
    skin = get_skin_by_id(skin_id)
    
    if not skin or not skin['is_active']:
        await call.answer("⚠️ هذه الشدة غير متوفرة حالياً!", show_alert=True)
        return
    
    # تخزين بيانات الشراء
    purchase_data[call.from_user.id] = {
        'skin_id': skin_id,
        'skin_name': skin['name'],
        'skin_price_usd': skin['price_usd']
    }
    
    stock_text = "غير محدود" if skin['stock'] == -1 else f"{skin['stock']} قطعة"
    
    text = f"""
🎮 <b>{skin['name']}</b> 🎮

━━━━━━━━━━━━━━━━━━━━
💰 <b>السعر:</b> {skin['price_usd']}{CURRENCY_USD}
📦 <b>المتبقي:</b> {stock_text}
━━━━━━━━━━━━━━━━━━━━

📌 <b>يرجى إرسال معرفك في لعبة PUBG:</b>
<code>Player ID</code> (أرقام فقط)
"""
    
    if skin['image_url']:
        await call.message.delete()
        await call.message.answer_photo(
            photo=skin['image_url'],
            caption=text,
            parse_mode="HTML"
        )
    else:
        await call.message.edit_text(text, parse_mode="HTML")
    
    await call.answer()
    await state.set_state(ShopStates.entering_player_id)
    
    
async def process_player_id(message: types.Message, state: FSMContext):
    """Process player ID input"""
    player_id = message.text.strip()
    
    if not player_id or not player_id.isdigit():
        await message.answer(
            "❌ <b>خطأ في الإدخال!</b>\n\n"
            "الرجاء إدخال معرف صحيح يتكون من <b>أرقام فقط</b>.\n"
            "أعد إرسال Player ID:",
            parse_mode="HTML"
        )
        return
    
    # حفظ Player ID
    if message.from_user.id in purchase_data:
        purchase_data[message.from_user.id]['player_id'] = player_id
        data = purchase_data[message.from_user.id]
        
        # عرض تأكيد الشراء
        text = f"""
🔄 <b>تأكيد عملية الشراء</b> 🔄

━━━━━━━━━━━━━━━━━━━━
🎮 <b>الشدة:</b> {data['skin_name']}
💰 <b>السعر:</b> {data['skin_price_usd']}{CURRENCY_USD}
🎯 <b>Player ID:</b> <code>{player_id}</code>
━━━━━━━━━━━━━━━━━━━━

✅ <b>هل أنت متأكد من رغبتك في شراء هذه الشدة؟</b>
"""
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=confirm_purchase_keyboard()
        )
        await state.set_state(ShopStates.confirming_order)
    else:
        await message.answer("❌ حدث خطأ، يرجى المحاولة مرة أخرى.")
        await state.clear()

async def confirm_purchase(call: types.CallbackQuery, state: FSMContext):
    """Confirm the purchase"""
    user_id = call.from_user.id
    
    if user_id not in purchase_data:
        await call.answer("⚠️ لا توجد عملية شراء نشطة!")
        return
    
    data = purchase_data[user_id]
    skin = get_skin_by_id(data['skin_id'])
    user = get_user_by_telegram_id(user_id)
    
    # التحقق من الرصيد
    if user['balance_usd'] < skin['price_usd']:
        text = f"""
❌ <b>رصيدك غير كافٍ!</b> ❌

━━━━━━━━━━━━━━━━━━━━
💰 <b>رصيدك الحالي:</b> {user['balance_usd']}{CURRENCY_USD}
💵 <b>سعر الشدة:</b> {skin['price_usd']}{CURRENCY_USD}
━━━━━━━━━━━━━━━━━━━━

💳 يرجى شحن الرصيد عبر /deposit
"""
        await call.message.edit_text(text, parse_mode="HTML")
        await call.answer()
        await state.clear()
        return
    
    # التحقق من المخزون فقط إذا كان محدوداً (stock > 0)
    if skin['stock'] == 0:
        await call.message.edit_text("❌ عذراً، هذه الشدة نفدت من المخزون!", parse_mode="HTML")
        await call.answer()
        await state.clear()
        return
    
    # خصم الرصيد
    update_balance(user['id'], skin['price_usd'], 'usd', 'subtract')
    
    # تحديث المخزون فقط إذا كان محدوداً (stock > 0)
    if skin['stock'] > 0:
        update_skin_stock(skin['id'])
    
    # إنشاء الطلب
    order_number = create_order(
        user_id=user['id'],
        skin_id=skin['id'],
        player_id=data['player_id'],
        amount_usd=skin['price_usd'],
        payment_method="balance"
    )
    
    # الحصول على الرصيد الجديد
    updated_user = get_user_by_telegram_id(user_id)
    
    text = f"""
✅ <b>تم شراء الشدة بنجاح!</b> ✅

━━━━━━━━━━━━━━━━━━━━
🎮 <b>الشدة:</b> {skin['name']}
💵 <b>السعر:</b> {skin['price_usd']}{CURRENCY_USD}
🎯 <b>Player ID:</b> <code>{data['player_id']}</code>
🆔 <b>رقم الطلب:</b> <code>{order_number}</code>
💰 <b>الرصيد المتبقي:</b> {updated_user['balance_usd']}{CURRENCY_USD}
━━━━━━━━━━━━━━━━━━━━

🎁 تم إرسال الشدة إلى حساب PUBG الخاص بك.
📞 للاستفسار: @Ahmad_Shehade

شكراً لثقتك بنا! 💙
"""
    
    await call.message.edit_text(text, parse_mode="HTML")
    await call.answer()
    
    # تنظيف البيانات
    if user_id in purchase_data:
        del purchase_data[user_id]
    
    await state.clear()

async def cancel_purchase(call: types.CallbackQuery, state: FSMContext):
    """Cancel the purchase"""
    if call.from_user.id in purchase_data:
        del purchase_data[call.from_user.id]
    
    await call.message.edit_text("❌ تم إلغاء عملية الشراء.", parse_mode="HTML")
    await call.answer()
    await state.clear()

def get_category_name(category_code: str) -> str:
    """Get category display name"""
    from config import CATEGORIES
    if isinstance(CATEGORIES.get(category_code), dict):
        return CATEGORIES.get(category_code, {}).get('name', category_code)
    return CATEGORIES.get(category_code, category_code)