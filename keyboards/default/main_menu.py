# keyboards/default/main_menu.py
from telebot import types

def main_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🚕 Taksi chaqirish", "📦 Pochta yuborish")
    kb.row("🚗 Haydovchi bo'lish")
    return kb

def direction_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.row("➡️ Toshkentdan > Namanganga")
    kb.row("⬅️ Namangandan > Toshkentga")
    kb.row("🔙 Ortga")
    return kb

def passengers_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.row("1", "2")
    kb.row("3", "4")
    kb.row("5+")
    kb.row("🔙 Ortga")
    return kb

def phone_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    btn = types.KeyboardButton("📱 Raqamni yuborish", request_contact=True)
    kb.row(btn)
    kb.row("🔙 Ortga")
    return kb

def admin_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🆔 ID", "📊 Statistika")
    kb.row("📥 Excel")
    kb.row("🔙 Chiqish")
    return kb
