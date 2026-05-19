import sqlite3
import random
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import DATABASE_PATH, ADMIN_ID, EXCHANGE_RATE

conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
cursor = conn.cursor()

# =========================
# CREATE ALL TABLES
# =========================

def init_database():
    """Initialize all database tables"""
    
    # Users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id INTEGER UNIQUE NOT NULL,
        first_name TEXT,
        last_name TEXT,
        username TEXT,
        phone TEXT,
        balance_usd REAL DEFAULT 0,
        balance_syp REAL DEFAULT 0,
        is_admin INTEGER DEFAULT 0,
        total_spent_usd REAL DEFAULT 0,
        total_spent_syp REAL DEFAULT 0,
        orders_count INTEGER DEFAULT 0,
        is_banned INTEGER DEFAULT 0,
        ban_reason TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Skins table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS skins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT DEFAULT 'weapon',
        rarity TEXT DEFAULT 'common',
        image_url TEXT,
        price_usd REAL NOT NULL,
        price_syp REAL NOT NULL,
        stock INTEGER DEFAULT 0,
        description TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Orders table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_number TEXT UNIQUE NOT NULL,
        user_id INTEGER,
        skin_id INTEGER,
        player_id TEXT,
        amount_usd REAL,
        amount_syp REAL,
        payment_method TEXT,
        payment_currency TEXT DEFAULT 'usd',
        payment_status TEXT DEFAULT 'pending',
        order_status TEXT DEFAULT 'pending',
        transaction_id TEXT,
        proof_image TEXT,
        admin_note TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (skin_id) REFERENCES skins(id)
    )
    """)
    
    # Deposits table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS deposits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        deposit_number TEXT UNIQUE NOT NULL,
        user_id INTEGER,
        amount_usd REAL,
        amount_syp REAL,
        payment_method TEXT,
        payment_status TEXT DEFAULT 'pending',
        proof_image TEXT,
        admin_note TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    # Transactions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL,
        type TEXT DEFAULT 'deposit',
        payment_method TEXT,
        status TEXT DEFAULT 'pending',
        transaction_id TEXT UNIQUE,
        admin_id INTEGER,
        note TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    
    # Exchange rate history
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exchange_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rate REAL NOT NULL,
        set_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    
    # Insert default exchange rate
    cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('exchange_rate', ?)", (EXCHANGE_RATE,))
    conn.commit()

# استدعاء تهيئة قاعدة البيانات
init_database()

# =========================
# EXCHANGE RATE FUNCTIONS
# =========================

def get_exchange_rate() -> float:
    """Get current exchange rate (USD to SYP)"""
    cursor.execute("SELECT value FROM settings WHERE key = 'exchange_rate'")
    result = cursor.fetchone()
    return float(result[0]) if result else EXCHANGE_RATE

def update_exchange_rate(rate: float, admin_id: int) -> bool:
    """Update exchange rate"""
    cursor.execute("UPDATE settings SET value = ?, updated_at = CURRENT_TIMESTAMP WHERE key = 'exchange_rate'", (rate,))
    if cursor.rowcount == 0:
        cursor.execute("INSERT INTO settings (key, value) VALUES ('exchange_rate', ?)", (rate,))
    cursor.execute("INSERT INTO exchange_rates (rate, set_by) VALUES (?, ?)", (rate, admin_id))
    conn.commit()
    return True

def usd_to_syp(usd: float) -> float:
    """Convert USD to SYP"""
    rate = get_exchange_rate()
    return usd * rate

def syp_to_usd(syp: float) -> float:
    """Convert SYP to USD"""
    rate = get_exchange_rate()
    return syp / rate

# =========================
# USER FUNCTIONS
# =========================

def get_or_create_user(telegram_id: int, first_name: str = "", last_name: str = "", username: str = "", phone: str = "") -> Dict[str, Any]:
    """Get user or create if not exists"""
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    
    if not user:
        is_admin = 1 if telegram_id == ADMIN_ID else 0
        
        cursor.execute("""
        INSERT INTO users (telegram_id, first_name, last_name, username, phone, is_admin, is_banned)
        VALUES (?, ?, ?, ?, ?, ?, 0)
        """, (telegram_id, first_name, last_name, username, phone, is_admin))
        conn.commit()
        
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        user = cursor.fetchone()
    
    return {
        'id': user[0],
        'telegram_id': user[1],
        'first_name': user[2],
        'last_name': user[3],
        'username': user[4],
        'phone': user[5],
        'balance_usd': user[6],
        'balance_syp': user[7],
        'is_admin': bool(user[8]),
        'total_spent_usd': user[9],
        'total_spent_syp': user[10],
        'orders_count': user[11],
        'is_banned': bool(user[12]) if len(user) > 12 else False,
        'ban_reason': user[13] if len(user) > 13 else None,
        'created_at': user[14] if len(user) > 14 else None
    }

def get_user_by_telegram_id(telegram_id: int) -> Optional[Dict[str, Any]]:
    """Get user by telegram ID"""
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    if user:
        return {
            'id': user[0],
            'telegram_id': user[1],
            'first_name': user[2],
            'last_name': user[3],
            'username': user[4],
            'phone': user[5],
            'balance_usd': user[6],
            'balance_syp': user[7],
            'is_admin': bool(user[8]),
            'total_spent_usd': user[9],
            'total_spent_syp': user[10],
            'orders_count': user[11],
            'is_banned': bool(user[12]) if len(user) > 12 else False,
            'ban_reason': user[13] if len(user) > 13 else None,
            'created_at': user[14] if len(user) > 14 else None
        }
    return None

def update_balance(user_id: int, amount: float, currency: str = 'usd', operation: str = 'add') -> bool:
    """Update user balance"""
    if currency == 'usd':
        if operation == 'add':
            cursor.execute("UPDATE users SET balance_usd = balance_usd + ? WHERE id = ?", (amount, user_id))
        else:
            cursor.execute("UPDATE users SET balance_usd = balance_usd - ? WHERE id = ? AND balance_usd >= ?", (amount, user_id, amount))
    else:
        if operation == 'add':
            cursor.execute("UPDATE users SET balance_syp = balance_syp + ? WHERE id = ?", (amount, user_id))
        else:
            cursor.execute("UPDATE users SET balance_syp = balance_syp - ? WHERE id = ? AND balance_syp >= ?", (amount, user_id, amount))
    
    conn.commit()
    return cursor.rowcount > 0

def get_all_users(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    cursor.execute("""
    SELECT * FROM users 
    ORDER BY created_at DESC 
    LIMIT ? OFFSET ?
    """, (limit, offset))
    users = cursor.fetchall()
    return [{
        'id': u[0],
        'telegram_id': u[1],
        'first_name': u[2],
        'username': u[4],
        'balance_usd': u[6],
        'balance_syp': u[7],
        'is_admin': bool(u[8]),
        'total_spent_usd': u[9],
        'orders_count': u[11],
        'is_banned': bool(u[12]) if len(u) > 12 else False
    } for u in users]

def count_users() -> int:
    cursor.execute("SELECT COUNT(*) FROM users")
    return cursor.fetchone()[0]

def search_users(query: str) -> List[Dict[str, Any]]:
    cursor.execute("""
    SELECT * FROM users 
    WHERE CAST(telegram_id AS TEXT) LIKE ? OR username LIKE ? OR first_name LIKE ?
    LIMIT 20
    """, (f"%{query}%", f"%{query}%", f"%{query}%"))
    users = cursor.fetchall()
    return [{
        'id': u[0],
        'telegram_id': u[1],
        'first_name': u[2],
        'username': u[4],
        'balance_usd': u[6],
        'is_admin': bool(u[8]),
        'is_banned': bool(u[12]) if len(u) > 12 else False
    } for u in users]

# =========================
# SKINS FUNCTIONS
# =========================

def get_skins(category: str = None, rarity: str = None, active_only: bool = True) -> List[Dict[str, Any]]:
    """Get skins with filters"""
    query = "SELECT * FROM skins WHERE 1=1"
    params = []
    
    if active_only:
        query += " AND is_active = 1"
    if category:
        query += " AND category = ?"
        params.append(category)
    if rarity:
        query += " AND rarity = ?"
        params.append(rarity)
    
    query += " AND (stock = -1 OR stock > 0)"
    query += " ORDER BY price_usd ASC"
    
    cursor.execute(query, params)
    skins = cursor.fetchall()
    
    return [{
        'id': s[0],
        'name': s[1],
        'category': s[2],
        'rarity': s[3],
        'image_url': s[4],
        'price_usd': s[5],
        'price_syp': s[6],
        'stock': s[7],
        'description': s[8],
        'is_active': bool(s[9])
    } for s in skins]

def get_skin_by_id(skin_id: int) -> Optional[Dict[str, Any]]:
    cursor.execute("SELECT * FROM skins WHERE id = ?", (skin_id,))
    skin = cursor.fetchone()
    if skin:
        return {
            'id': skin[0],
            'name': skin[1],
            'category': skin[2],
            'rarity': skin[3],
            'image_url': skin[4],
            'price_usd': skin[5],
            'price_syp': skin[6],
            'stock': skin[7],
            'description': skin[8],
            'is_active': bool(skin[9])
        }
    return None

def add_skin(name: str, price_usd: float, stock: int = -1, category: str = "weapon", rarity: str = "common", description: str = "", image_url: str = None) -> int:
    """Add new skin and return its ID (stock = -1 means unlimited)"""
    price_syp = usd_to_syp(price_usd)
    
    cursor.execute("""
    INSERT INTO skins (name, category, rarity, image_url, price_usd, price_syp, stock, description, is_active)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
    """, (name, category, rarity, image_url, price_usd, price_syp, stock, description))
    conn.commit()
    return cursor.lastrowid

def update_skin(skin_id: int, **kwargs) -> bool:
    """Update skin details"""
    allowed_fields = ['name', 'category', 'rarity', 'image_url', 'price_usd', 'price_syp', 'stock', 'description', 'is_active']
    fields = []
    values = []
    
    for key, value in kwargs.items():
        if key in allowed_fields:
            fields.append(f"{key} = ?")
            values.append(value)
    
    if not fields:
        return False
    
    values.append(skin_id)
    query = f"UPDATE skins SET {', '.join(fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    return cursor.rowcount > 0

def update_skin_stock(skin_id: int, quantity: int = 1) -> bool:
    cursor.execute("UPDATE skins SET stock = stock - ? WHERE id = ? AND stock >= ?", (quantity, skin_id, quantity))
    conn.commit()
    return cursor.rowcount > 0

def count_skins(active_only: bool = True) -> int:
    cursor.execute("SELECT COUNT(*) FROM skins WHERE is_active = 1 OR ? = 0", (0 if active_only else 1,))
    return cursor.fetchone()[0]

def get_categories_with_counts() -> Dict[str, dict]:
    from config import CATEGORIES
    result = {}
    for key, data in CATEGORIES.items():
        cursor.execute("SELECT COUNT(*), MIN(price_usd), MAX(price_usd) FROM skins WHERE category = ? AND is_active = 1", (key,))
        count, min_price, max_price = cursor.fetchone()
        result[key] = {
            'name': data['name'],
            'icon': data['icon'],
            'count': count or 0,
            'min_price': min_price or 0,
            'max_price': max_price or 0
        }
    return result

def get_rarities_with_counts() -> Dict[str, dict]:
    from config import RARITY
    result = {}
    for key, data in RARITY.items():
        cursor.execute("SELECT COUNT(*) FROM skins WHERE rarity = ? AND is_active = 1", (key,))
        count = cursor.fetchone()[0]
        result[key] = {
            'name': data['name'],
            'emoji': data['emoji'],
            'count': count or 0
        }
    return result

# =========================
# ORDER FUNCTIONS
# =========================

def generate_order_number() -> str:
    return f"ORD{int(time.time())}{random.randint(100, 999)}"

def generate_deposit_number() -> str:
    return f"DEP{int(time.time())}{random.randint(100, 999)}"

def create_order(user_id: int, skin_id: int, player_id: str, amount_usd: float, payment_method: str, currency: str = 'usd') -> str:
    order_number = generate_order_number()
    amount_syp = usd_to_syp(amount_usd)
    
    cursor.execute("""
    INSERT INTO orders (order_number, user_id, skin_id, player_id, amount_usd, amount_syp, payment_method, payment_currency, payment_status, order_status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', 'pending')
    """, (order_number, user_id, skin_id, player_id, amount_usd, amount_syp, payment_method, currency))
    conn.commit()
    
    cursor.execute("UPDATE users SET orders_count = orders_count + 1 WHERE id = ?", (user_id,))
    conn.commit()
    
    return order_number

def get_user_orders(telegram_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    cursor.execute("""
    SELECT o.order_number, o.amount_usd, o.amount_syp, o.payment_method, o.payment_status, 
           o.player_id, o.created_at, s.name as skin_name, s.rarity
    FROM orders o
    JOIN skins s ON o.skin_id = s.id
    JOIN users u ON o.user_id = u.id
    WHERE u.telegram_id = ?
    ORDER BY o.created_at DESC
    LIMIT ?
    """, (telegram_id, limit))
    
    orders = cursor.fetchall()
    return [{
        'order_number': o[0],
        'amount_usd': o[1],
        'amount_syp': o[2],
        'payment_method': o[3],
        'payment_status': o[4],
        'player_id': o[5],
        'created_at': o[6],
        'skin_name': o[7],
        'rarity': o[8]
    } for o in orders]

def get_all_orders(status: str = None, limit: int = 50) -> List[Dict[str, Any]]:
    if status:
        cursor.execute("""
        SELECT o.order_number, o.amount_usd, o.payment_method, o.payment_status,
               o.created_at, u.first_name, u.username, s.name as skin_name
        FROM orders o
        JOIN users u ON o.user_id = u.id
        JOIN skins s ON o.skin_id = s.id
        WHERE o.payment_status = ?
        ORDER BY o.created_at DESC
        LIMIT ?
        """, (status, limit))
    else:
        cursor.execute("""
        SELECT o.order_number, o.amount_usd, o.payment_method, o.payment_status,
               o.created_at, u.first_name, u.username, s.name as skin_name
        FROM orders o
        JOIN users u ON o.user_id = u.id
        JOIN skins s ON o.skin_id = s.id
        ORDER BY o.created_at DESC
        LIMIT ?
        """, (limit,))
    
    orders = cursor.fetchall()
    return [{
        'order_number': o[0],
        'amount_usd': o[1],
        'payment_method': o[2],
        'payment_status': o[3],
        'created_at': o[4],
        'user_name': o[5],
        'username': o[6],
        'skin_name': o[7]
    } for o in orders]

def get_order_by_number(order_number: str) -> Optional[Dict[str, Any]]:
    cursor.execute("""
    SELECT o.*, u.telegram_id, u.first_name, u.username, s.name as skin_name, s.rarity
    FROM orders o
    JOIN users u ON o.user_id = u.id
    JOIN skins s ON o.skin_id = s.id
    WHERE o.order_number = ?
    """, (order_number,))
    order = cursor.fetchone()
    if order:
        return {
            'id': order[0],
            'order_number': order[1],
            'user_id': order[2],
            'skin_id': order[3],
            'player_id': order[4],
            'amount_usd': order[5],
            'amount_syp': order[6],
            'payment_method': order[7],
            'payment_currency': order[8],
            'payment_status': order[9],
            'order_status': order[10],
            'transaction_id': order[11],
            'proof_image': order[12],
            'admin_note': order[13],
            'created_at': order[14],
            'telegram_id': order[16],
            'first_name': order[17],
            'username': order[18],
            'skin_name': order[19],
            'rarity': order[20]
        }
    return None

def confirm_order_payment(order_number: str, admin_id: int) -> bool:
    order = get_order_by_number(order_number)
    if not order:
        return False
    
    cursor.execute("""
    UPDATE orders 
    SET payment_status = 'completed', order_status = 'completed', 
        admin_note = 'تم تأكيد الدفع وتسليم الشدة',
        updated_at = CURRENT_TIMESTAMP
    WHERE order_number = ?
    """, (order_number,))
    
    cursor.execute("""
    UPDATE users 
    SET total_spent_usd = total_spent_usd + ? 
    WHERE id = ?
    """, (order['amount_usd'], order['user_id']))
    
    cursor.execute("UPDATE skins SET stock = stock - 1 WHERE id = ? AND stock > 0", (order['skin_id'],))
    
    conn.commit()
    return True

def reject_order(order_number: str, reason: str, admin_id: int) -> bool:
    """Reject order and refund if needed"""
    order = get_order_by_number(order_number)
    if not order:
        return False
    
    cursor.execute("""
    UPDATE orders 
    SET payment_status = 'failed', order_status = 'cancelled', 
        admin_note = ?,
        updated_at = CURRENT_TIMESTAMP
    WHERE order_number = ?
    """, (reason, order_number))
    
    if order['payment_status'] == 'completed':
        update_balance(order['user_id'], order['amount_usd'], 'usd', 'add')
    
    conn.commit()
    return cursor.rowcount > 0

# =========================
# DEPOSIT FUNCTIONS
# =========================

def create_deposit(user_id: int, amount_usd: float, payment_method: str) -> str:
    deposit_number = generate_deposit_number()
    amount_syp = usd_to_syp(amount_usd)
    
    cursor.execute("""
    INSERT INTO deposits (deposit_number, user_id, amount_usd, amount_syp, payment_method, payment_status)
    VALUES (?, ?, ?, ?, ?, 'pending')
    """, (deposit_number, user_id, amount_usd, amount_syp, payment_method))
    conn.commit()
    
    return deposit_number

def get_user_deposits(telegram_id: int, limit: int = 20) -> List[Dict[str, Any]]:
    """Get user deposits by telegram ID"""
    cursor.execute("""
    SELECT d.deposit_number, d.amount_usd, d.amount_syp, d.payment_method, d.payment_status, d.created_at
    FROM deposits d
    JOIN users u ON d.user_id = u.id
    WHERE u.telegram_id = ?
    ORDER BY d.created_at DESC
    LIMIT ?
    """, (telegram_id, limit))
    
    deposits = cursor.fetchall()
    return [{
        'deposit_number': d[0],
        'amount_usd': d[1],
        'amount_syp': d[2],
        'payment_method': d[3],
        'payment_status': d[4],
        'created_at': d[5]
    } for d in deposits]

def get_pending_deposits() -> List[Dict[str, Any]]:
    """Get all pending deposits"""
    cursor.execute("""
    SELECT d.deposit_number, d.amount_usd, d.amount_syp, d.payment_method, d.created_at, 
           u.first_name, u.username, u.telegram_id
    FROM deposits d
    JOIN users u ON d.user_id = u.id
    WHERE d.payment_status = 'pending'
    ORDER BY d.created_at DESC
    """)
    deposits = cursor.fetchall()
    return [{
        'deposit_number': d[0],
        'amount_usd': d[1],
        'amount_syp': d[2],
        'payment_method': d[3],
        'created_at': d[4],
        'user_name': d[5],
        'username': d[6],
        'telegram_id': d[7]
    } for d in deposits]
    
def confirm_deposit(deposit_number: str, admin_id: int) -> bool:
    cursor.execute("SELECT * FROM deposits WHERE deposit_number = ?", (deposit_number,))
    deposit = cursor.fetchone()
    
    if not deposit:
        return False
    
    cursor.execute("""
    UPDATE deposits 
    SET payment_status = 'completed', admin_note = 'تم تأكيد الإيداع', updated_at = CURRENT_TIMESTAMP
    WHERE deposit_number = ?
    """, (deposit_number,))
    
    update_balance(deposit[2], deposit[3], 'usd', 'add')
    
    conn.commit()
    return True

def get_deposit_by_number(deposit_number: str) -> Optional[Dict[str, Any]]:
    """Get deposit by deposit number"""
    cursor.execute("""
    SELECT d.*, u.telegram_id, u.first_name, u.username
    FROM deposits d
    JOIN users u ON d.user_id = u.id
    WHERE d.deposit_number = ?
    """, (deposit_number,))
    deposit = cursor.fetchone()
    if deposit:
        return {
            'id': deposit[0],
            'deposit_number': deposit[1],
            'user_id': deposit[2],
            'amount_usd': deposit[3],
            'amount_syp': deposit[4],
            'payment_method': deposit[5],
            'payment_status': deposit[6],
            'proof_image': deposit[7],
            'admin_note': deposit[8],
            'created_at': deposit[9],
            'telegram_id': deposit[11],
            'first_name': deposit[12],
            'username': deposit[13]
        }
    return None

def update_deposit_status(deposit_number: str, status: str, admin_note: str = None) -> bool:
    """Update deposit status"""
    cursor.execute("""
    UPDATE deposits 
    SET payment_status = ?, admin_note = ?, updated_at = CURRENT_TIMESTAMP
    WHERE deposit_number = ?
    """, (status, admin_note, deposit_number))
    conn.commit()
    return cursor.rowcount > 0

def update_deposit_proof(deposit_number: str, proof_image: str) -> bool:
    """Update deposit with proof image"""
    cursor.execute("""
    UPDATE deposits 
    SET proof_image = ?, updated_at = CURRENT_TIMESTAMP
    WHERE deposit_number = ?
    """, (proof_image, deposit_number))
    conn.commit()
    return cursor.rowcount > 0

def get_pending_deposits_with_proof() -> List[Dict[str, Any]]:
    """Get all pending deposits that have proof image"""
    cursor.execute("""
    SELECT d.deposit_number, d.amount_usd, d.amount_syp, d.payment_method, d.proof_image, d.created_at, 
           u.first_name, u.username, u.telegram_id
    FROM deposits d
    JOIN users u ON d.user_id = u.id
    WHERE d.payment_status = 'pending' AND d.proof_image IS NOT NULL
    ORDER BY d.created_at DESC
    """)
    deposits = cursor.fetchall()
    return [{
        'deposit_number': d[0],
        'amount_usd': d[1],
        'amount_syp': d[2],
        'payment_method': d[3],
        'proof_image': d[4],
        'created_at': d[5],
        'user_name': d[6],
        'username': d[7],
        'telegram_id': d[8]
    } for d in deposits]

# =========================
# TRANSACTIONS FUNCTIONS
# =========================

def add_transaction(user_id: int, amount: float, trans_type: str, payment_method: str = None, admin_id: int = None) -> str:
    """Add transaction record"""
    transaction_id = f"TXN{int(time.time())}{random.randint(100, 999)}"
    
    cursor.execute("""
    INSERT INTO transactions (user_id, amount, type, payment_method, transaction_id, admin_id, status)
    VALUES (?, ?, ?, ?, ?, ?, 'completed')
    """, (user_id, amount, trans_type, payment_method, transaction_id, admin_id))
    conn.commit()
    
    if trans_type == 'deposit':
        update_balance(user_id, amount, 'usd', 'add')
    
    return transaction_id

# =========================
# STATISTICS FUNCTIONS
# =========================

def get_statistics() -> Dict[str, Any]:
    # Total sales USD
    cursor.execute("SELECT COALESCE(SUM(amount_usd), 0) FROM orders WHERE payment_status = 'completed'")
    total_sales_usd = cursor.fetchone()[0]
    
    # Today sales
    cursor.execute("""
    SELECT COALESCE(SUM(amount_usd), 0) FROM orders 
    WHERE payment_status = 'completed' AND DATE(created_at) = DATE('now')
    """)
    today_sales = cursor.fetchone()[0]
    
    # Monthly sales
    cursor.execute("""
    SELECT COALESCE(SUM(amount_usd), 0) FROM orders 
    WHERE payment_status = 'completed' AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')
    """)
    monthly_sales = cursor.fetchone()[0]
    
    # Pending orders
    cursor.execute("SELECT COUNT(*) FROM orders WHERE payment_status = 'pending'")
    pending_orders = cursor.fetchone()[0]
    
    # Pending deposits
    cursor.execute("SELECT COUNT(*) FROM deposits WHERE payment_status = 'pending'")
    pending_deposits = cursor.fetchone()[0]
    
    # Total users
    total_users = count_users()
    
    # Active users (with orders)
    cursor.execute("SELECT COUNT(DISTINCT user_id) FROM orders")
    active_users = cursor.fetchone()[0] or 0
    
    # Total skins
    total_skins = count_skins()
    
    # Low stock skins
    cursor.execute("SELECT COUNT(*) FROM skins WHERE stock > 0 AND stock < 5 AND is_active = 1")
    low_stock = cursor.fetchone()[0]
    
    # Total orders
    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]
    
    # Exchange rate
    exchange_rate = get_exchange_rate()
    
    return {
        'total_sales_usd': total_sales_usd,
        'today_sales': today_sales,
        'monthly_sales': monthly_sales,
        'pending_orders': pending_orders,
        'pending_deposits': pending_deposits,
        'total_users': total_users,
        'active_users': active_users,
        'total_skins': total_skins,
        'low_stock': low_stock,
        'total_orders': total_orders,
        'exchange_rate': exchange_rate
    }

# =========================
# PAYMENT SETTINGS FUNCTIONS
# =========================

def get_payment_settings() -> List[Dict[str, Any]]:
    from config import PAYMENT_METHODS
    return [{
        'name': key,
        'display_name': method['name'],
        'number': method['number'],
        'owner': method['owner']
    } for key, method in PAYMENT_METHODS.items()]

def update_payment_setting(method_name: str, **kwargs) -> bool:
    return True

def update_all_skin_prices():
    """Update all skin prices in SYP based on current exchange rate"""
    rate = get_exchange_rate()
    cursor.execute("UPDATE skins SET price_syp = price_usd * ?", (rate,))
    conn.commit()
    return cursor.rowcount

# =========================
# BAN FUNCTIONS
# =========================

def ban_user(telegram_id: int, reason: str = "") -> bool:
    """Ban a user by telegram ID"""
    cursor.execute("UPDATE users SET is_banned = 1, ban_reason = ?, updated_at = CURRENT_TIMESTAMP WHERE telegram_id = ?", (reason, telegram_id))
    conn.commit()
    return cursor.rowcount > 0

def unban_user(telegram_id: int) -> bool:
    """Unban a user by telegram ID"""
    cursor.execute("UPDATE users SET is_banned = 0, ban_reason = NULL, updated_at = CURRENT_TIMESTAMP WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    return cursor.rowcount > 0

def is_user_banned(telegram_id: int) -> bool:
    """Check if a user is banned"""
    cursor.execute("SELECT is_banned FROM users WHERE telegram_id = ?", (telegram_id,))
    result = cursor.fetchone()
    return result[0] == 1 if result else False

def get_banned_users(limit: int = 50) -> List[Dict[str, Any]]:
    """Get list of banned users"""
    cursor.execute("""
    SELECT telegram_id, first_name, username, ban_reason, updated_at 
    FROM users 
    WHERE is_banned = 1 
    ORDER BY updated_at DESC 
    LIMIT ?
    """, (limit,))
    users = cursor.fetchall()
    return [{
        'telegram_id': u[0],
        'first_name': u[1],
        'username': u[2],
        'reason': u[3] or 'غير محدد',
        'banned_at': u[4]
    } for u in users]

print("✅ Database initialized successfully!")