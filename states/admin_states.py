# states/admin_states.py
from aiogram.fsm.state import State, StatesGroup

class AdminStates(StatesGroup):
    """Admin panel states for managing bot"""
    
    # Skin management
    waiting_for_skin_name = State()
    waiting_for_skin_price = State()
    waiting_for_skin_stock = State()
    waiting_for_skin_category = State()
    waiting_for_skin_rarity = State()
    waiting_for_skin_image = State()
    waiting_for_skin_description = State()
    
    # Edit skin
    waiting_for_edit_skin_id = State()
    waiting_for_edit_skin_field = State()
    waiting_for_edit_skin_value = State()
    
    # Balance management
    waiting_for_balance_user = State()
    waiting_for_balance_amount = State()
    waiting_for_balance_currency = State()
    
    # Broadcast
    waiting_for_broadcast = State()
    
    # Search
    waiting_for_search_user = State()
    
    # Orders
    waiting_for_reject_reason = State()
    waiting_for_order_number = State()
    
    # Exchange rate
    waiting_for_exchange_rate = State()
    
    # Deposit management
    waiting_for_deposit_number = State()
    waiting_for_deposit_action = State()
    
    # Settings
    waiting_for_settings_key = State()
    waiting_for_settings_value = State()
    
    # Ban management
    waiting_for_ban_reason = State()