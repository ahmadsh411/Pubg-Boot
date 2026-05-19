from aiogram import types
from db.database import get_or_create_user
from keyboards.inline import main_keyboard
from config import CURRENCY_USD, CURRENCY_SYP
from db.database import is_user_banned

async def start_handler(message: types.Message):
    """Handle /start command"""
    user = get_or_create_user(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name or "",
        username=message.from_user.username or ""
    )
    
    # ✅ لا حاجة للتحقق من الحظر هنا لأن الميدلوير سيمنع الوصول أصلاً
    
    welcome_text = f"""
🎮 <b>مرحباً بك في متجر شدات PUBG</b> 🎮

━━━━━━━━━━━━━━━━━━━━
👤 <b>الاسم:</b> {message.from_user.first_name}
💰 <b>رصيدك:</b> {user['balance_usd']} {CURRENCY_USD} / {user['balance_syp']:,.0f} {CURRENCY_SYP}
📦 <b>عدد طلباتك:</b> {user['orders_count']}
━━━━━━━━━━━━━━━━━━━━

✨ <b>مميزات البوت:</b>
• 🛍️ شراء شدات PUBG بسهولة
• 💳 شحن رصيد عبر شام كاش/سيرياتيل
• 📦 متابعة طلباتك
• 👑 نظام أدمن متكامل

📋 <b>اختر الخدمة التي تريدها من الأزرار أدناه:</b>
"""
    
    await message.answer(
        welcome_text,
        parse_mode="HTML",
        reply_markup=main_keyboard(
            telegram_id=message.from_user.id,
            is_admin=user['is_admin']
        )
    )
    
async def check_not_banned(bot, message):
    user_id = message.from_user.id
    if is_user_banned(user_id):
        await message.answer(
            "🔨 <b>حسابك محظور من استخدام البوت!</b>\n\n"
            "📞 للاستفسار: @Ahmad_Shehade",
            parse_mode="HTML"
        )
        return False
    return True    