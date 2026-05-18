import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
TOKEN = os.getenv("TOKEN", "8721703070:AAGm1kE6Gwt507b_uCRYqMSnJHnxa-z0awA")
ADMIN_ID = int(os.getenv("ADMIN_ID", 7453447854))

# Currency Settings
CURRENCY_USD = "$"
CURRENCY_SYP = "ل.س"
DEFAULT_BALANCE_USD = 0

# Exchange Rate (USD to SYP)
EXCHANGE_RATE = float(os.getenv("EXCHANGE_RATE", 15000))

# Payment Methods with Real Data
PAYMENT_METHODS = {
    "sham_cash": {
        "name": "🏦 شام كاش",
        "number": "06ff99d12f3b34d7956e3caaf756873e",  # الرمز الطويل لشام كاش
        "owner": "أحمد شحادة",
        "instructions": "🔹 قم بتحويل المبلغ إلى الرمز الطويل أعلاه\n🔹 أرسل صورة الإيداع بعد التحويل\n🔹 سيتم إضافة الرصيد خلال 5 دقائق"
    },
    "syr_plus": {
        "name": "📱 سيرياتيل كاش",
        "number": "0934612951",  # رقم سيرياتيل
        "owner": "أحمد شحادة",
        "instructions": "🔹 قم بتحويل المبلغ إلى الرقم أعلاه عبر تطبيق سيرياتيل كاش\n🔹 أرسل صورة الإيداع بعد التحويل\n🔹 سيتم إضافة الرصيد خلال 5 دقائق"
    },
    "mtn_cash": {
        "name": "📱 MTN كاش",
        "number": "0957577678",  # رقم MTN
        "owner": "أحمد شحادة",
        "instructions": "🔹 قم بتحويل المبلغ إلى الرقم أعلاه عبر تطبيق MTN كاش\n🔹 أرسل صورة الإيداع بعد التحويل\n🔹 سيتم إضافة الرصيد خلال 5 دقائق"
    }
}

# Database
DATABASE_PATH = "pubg_bot.db"

# Categories for skins
CATEGORIES = {
    "weapon": {"name": "🔫 أسلحة", "icon": "🔫", "color": "🔴"},
    "vehicle": {"name": "🚗 مركبات", "icon": "🚗", "color": "🟢"},
    "outfit": {"name": "👕 أزياء", "icon": "👕", "color": "🔵"},
    "emote": {"name": "💃 حركات", "icon": "💃", "color": "🟡"},
    "bundle": {"name": "📦 حزم", "icon": "📦", "color": "🟣"},
    "rare": {"name": "💎 نادرة", "icon": "💎", "color": "⚪"}
}

# Skin Rarity
RARITY = {
    "common": {"name": "عادي", "emoji": "⬜", "color": "#FFFFFF"},
    "rare": {"name": "نادر", "emoji": "🟦", "color": "#3498db"},
    "epic": {"name": "ملحمي", "emoji": "🟪", "color": "#9b59b6"},
    "legendary": {"name": "أسطوري", "emoji": "🟧", "color": "#e67e22"},
    "mythic": {"name": "خرافي", "emoji": "🟥", "color": "#e74c3c"}
}