# middlewares/ban_middleware.py
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from typing import Callable, Dict, Any, Awaitable
from db.database import is_user_banned

class BanMiddleware(BaseMiddleware):
    """Middleware to check if user is banned before processing any update"""
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        # الحصول على معرف المستخدم
        user_id = None
        if isinstance(event, Message):
            user_id = event.from_user.id
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
        
        # التحقق من الحظر (تجاهل الأدمن)
        if user_id and user_id != data.get('admin_id'):
            if is_user_banned(user_id):
                # إرسال رسالة للمستخدم المحظور
                if isinstance(event, Message):
                    await event.answer(
                        "🔨 <b>حسابك محظور من استخدام البوت!</b>\n\n"
                        "📞 للاستفسار: @Ahmad_Shehade",
                        parse_mode="HTML"
                    )
                elif isinstance(event, CallbackQuery):
                    await event.answer("⚠️ حسابك محظور!", show_alert=True)
                return  # منع تنفيذ الأمر
        
        # تنفيذ الأمر إذا لم يكن محظوراً
        return await handler(event, data)