from aiogram import types
from config import CATEGORIES, CURRENCY_USD, CURRENCY_SYP, RARITY, PAYMENT_METHODS

def main_keyboard(telegram_id: int = None, is_admin: bool = False):
    """Main menu keyboard"""
    buttons = [
        [
            types.InlineKeyboardButton(text="🛍️ المتجر", callback_data="shop"),
            types.InlineKeyboardButton(text="💰 رصيدي", callback_data="balance")
        ],
        [
            types.InlineKeyboardButton(text="📦 طلباتي", callback_data="orders"),
            types.InlineKeyboardButton(text="💳 شحن رصيد", callback_data="deposit")
        ],
        [
            types.InlineKeyboardButton(text="📊 إيداعاتي", callback_data="my_deposits"),
            types.InlineKeyboardButton(text="💬 الدعم", callback_data="support")
        ]
    ]
    
    if is_admin:
        buttons.append([
            types.InlineKeyboardButton(text="👑 لوحة الأدمن", callback_data="admin_panel")
        ])
    
    return types.InlineKeyboardMarkup(inline_keyboard=buttons)

def shop_category_keyboard(categories_with_counts):
    """Shop categories keyboard"""
    buttons = []
    for key, data in categories_with_counts.items():
        if data['count'] > 0:
            buttons.append([
                types.InlineKeyboardButton(
                    text=f"{data['icon']} {data['name']} ({data['count']})",
                    callback_data=f"category:{key}"
                )
            ])
    
    buttons.append([types.InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_to_main")])
    return types.InlineKeyboardMarkup(inline_keyboard=buttons)

def shop_rarity_keyboard(rarities_with_counts):
    """Shop rarity filter keyboard"""
    buttons = []
    for key, data in rarities_with_counts.items():
        if data['count'] > 0:
            buttons.append([
                types.InlineKeyboardButton(
                    text=f"{data['emoji']} {data['name']} ({data['count']})",
                    callback_data=f"rarity:{key}"
                )
            ])
    
    buttons.append([types.InlineKeyboardButton(text="🔙 رجوع للمتجر", callback_data="back_to_shop")])
    return types.InlineKeyboardMarkup(inline_keyboard=buttons)

def shop_skins_keyboard(skins, category, rarity=None):
    """Shop skins keyboard - عرض أنيق للشدات"""
    buttons = []
    from config import RARITY
    
    for skin in skins:
        rarity_data = RARITY.get(skin['rarity'], RARITY['common'])
        stock_icon = "✅" if skin['stock'] > 10 else "⚠️" if skin['stock'] > 0 else "❌" if skin['stock'] == 0 else "♾️"
        
        buttons.append([
            types.InlineKeyboardButton(
                text=f"{rarity_data['emoji']} {skin['name']} - {skin['price_usd']}{CURRENCY_USD} {stock_icon}",
                callback_data=f"buy:{skin['id']}"
            )
        ])
    
    # ✅ زر الرجوع يعود إلى الفئات وليس إلى نفس المكان
    buttons.append([types.InlineKeyboardButton(text="🔙 رجوع إلى الفئات", callback_data=f"back_to_shop")])
    return types.InlineKeyboardMarkup(inline_keyboard=buttons)

def payment_methods_keyboard(methods, prefix="deposit"):
    """Payment methods keyboard with better display"""
    buttons = []
    for method in methods:
        display_name = method.get('display_name', method.get('name', method))
        # إضافة أيقونة مميزة لكل طريقة دفع
        if 'شام' in display_name:
            icon = "🏦"
        elif 'سيرياتيل' in display_name:
            icon = "📱"
        elif 'MTN' in display_name:
            icon = "📱"
        else:
            icon = "💳"
        
        buttons.append([
            types.InlineKeyboardButton(
                text=f"{icon} {display_name}",
                callback_data=f"{prefix}:{method['name']}"
            )
        ])
    
    buttons.append([types.InlineKeyboardButton(text="🔙 رجوع", callback_data="back_to_main")])
    return types.InlineKeyboardMarkup(inline_keyboard=buttons)

def confirm_deposit_keyboard():
    """Confirm deposit keyboard"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="✅ تم الدفع", callback_data="confirm_deposit"),
            types.InlineKeyboardButton(text="❌ إلغاء", callback_data="cancel_deposit")
        ]
    ])

def confirm_purchase_keyboard():
    """Confirm purchase keyboard"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="✅ تأكيد الشراء", callback_data="confirm_purchase"),
            types.InlineKeyboardButton(text="❌ إلغاء", callback_data="cancel_purchase")
        ]
    ])

def back_button(callback_data: str = "back_to_main"):
    """Simple back button"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="🔙 رجوع", callback_data=callback_data)]
    ])

def admin_panel_keyboard():
    """Admin panel main keyboard"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="📊 الإحصائيات", callback_data="admin_stats"),
            types.InlineKeyboardButton(text="👥 المستخدمين", callback_data="admin_users")
        ],
        [
            types.InlineKeyboardButton(text="➕ إضافة شدة", callback_data="admin_add_skin"),
            types.InlineKeyboardButton(text="✏️ تعديل شدة", callback_data="admin_edit_skin")
        ],
        [
            types.InlineKeyboardButton(text="💰 شحن رصيد", callback_data="admin_add_balance"),
            types.InlineKeyboardButton(text="📦 الطلبات", callback_data="admin_orders")
        ],
        [
            types.InlineKeyboardButton(text="💰 طلبات الإيداع", callback_data="admin_deposits"),
            types.InlineKeyboardButton(text="💱 سعر الصرف", callback_data="admin_exchange_rate")
        ],
        [
            types.InlineKeyboardButton(text="⚙️ الإعدادات", callback_data="admin_settings"),
            types.InlineKeyboardButton(text="📢 إشعار عام", callback_data="admin_broadcast")
        ],
        [
            types.InlineKeyboardButton(text="🔙 رجوع", callback_data="back_to_main")
        ]
    ])

def admin_orders_keyboard():
    """Admin orders management keyboard"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="⏳ طلبات معلقة", callback_data="admin_pending_orders"),
            types.InlineKeyboardButton(text="✅ طلبات مكتملة", callback_data="admin_completed_orders")
        ],
        [
            types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_panel")
        ]
    ])

def admin_users_keyboard():
    """Admin users management keyboard"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="📋 جميع المستخدمين", callback_data="admin_all_users"),
            types.InlineKeyboardButton(text="🔍 بحث", callback_data="admin_search_user")
        ],
        [
            types.InlineKeyboardButton(text="🔨 المستخدمين المحظورين", callback_data="show_banned_users")
        ],
        [
            types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_panel")
        ]
    ])

def admin_deposits_keyboard():
    """Admin deposits management keyboard"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="💰 طلبات إيداع معلقة", callback_data="admin_pending_deposits")
        ],
        [
            types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_panel")
        ]
    ])

def currency_selector_keyboard():
    """Currency selector for payment"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text=f"🇺🇸 دولار أمريكي {CURRENCY_USD}", callback_data="currency:usd"),
            types.InlineKeyboardButton(text=f"🇸🇾 ليرة سورية {CURRENCY_SYP}", callback_data="currency:syp")
        ],
        [types.InlineKeyboardButton(text="🔙 رجوع", callback_data="back_to_main")]
    ])

def deposit_action_keyboard(deposit_number: str):
    """Keyboard for deposit approval/rejection"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="✅ موافقة", callback_data=f"approve_deposit:{deposit_number}"),
            types.InlineKeyboardButton(text="❌ رفض", callback_data=f"reject_deposit:{deposit_number}")
        ]
    ])

def reject_reason_keyboard(deposit_number: str):
    """Keyboard for rejection reasons"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="💰 لم يتم التحويل", callback_data=f"reject_deposit:{deposit_number}:لم يتم التحويل"),
            types.InlineKeyboardButton(text="📝 مبلغ غير صحيح", callback_data=f"reject_deposit:{deposit_number}:المبلغ غير صحيح")
        ],
        [
            types.InlineKeyboardButton(text="🆔 رقم حساب خطأ", callback_data=f"reject_deposit:{deposit_number}:رقم الحساب خطأ"),
            types.InlineKeyboardButton(text="⏰ تأخر في التحويل", callback_data=f"reject_deposit:{deposit_number}:تأخر في التحويل")
        ],
        [
            types.InlineKeyboardButton(text="🔙 رجوع", callback_data=f"back_to_deposit:{deposit_number}")
        ]
    ])
    
def admin_user_actions_keyboard(telegram_id: int, is_banned: bool = False):
    """Keyboard for user actions (ban/unban)"""
    if is_banned:
        return types.InlineKeyboardMarkup(inline_keyboard=[
            [
                types.InlineKeyboardButton(text="🔓 فك الحظر", callback_data=f"unban_user:{telegram_id}"),
                types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_users")
            ]
        ])
    else:
        return types.InlineKeyboardMarkup(inline_keyboard=[
            [
                types.InlineKeyboardButton(text="🔨 حظر", callback_data=f"ban_user:{telegram_id}"),
                types.InlineKeyboardButton(text="💰 شحن رصيد", callback_data=f"charge_user:{telegram_id}")
            ],
            [
                types.InlineKeyboardButton(text="🔙 رجوع", callback_data="admin_users")
            ]
        ])

def ban_reason_keyboard(telegram_id: int):
    """Keyboard for ban reasons"""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="🚫 التخريب", callback_data=f"ban_reason:{telegram_id}:التخريب والإزعاج"),
            types.InlineKeyboardButton(text="💰 الاحتيال", callback_data=f"ban_reason:{telegram_id}:محاولة احتيال")
        ],
        [
            types.InlineKeyboardButton(text="📢 الإزعاج", callback_data=f"ban_reason:{telegram_id}:إزعاج المستخدمين"),
            types.InlineKeyboardButton(text="🔞 مخالفة", callback_data=f"ban_reason:{telegram_id}:مخالفة القوانين")
        ],
        [
            types.InlineKeyboardButton(text="✏️ سبب مخصص", callback_data=f"ban_custom:{telegram_id}")
        ],
        [
            types.InlineKeyboardButton(text="🔙 رجوع", callback_data=f"user_details:{telegram_id}")
        ]
    ])    