# passanger/text_handler.py
import re
from telebot import types
from keyboards.default.main_menu import main_menu_kb, direction_kb, passengers_kb, phone_kb
from keyboards.inline.inline import districts_inline
from utils.safe_telegram import safe_send_message, safe_edit_message
from .helper.flow import build_request_group_text
from config import DRIVERS_GROUP_ID
from keyboards.inline.inline import group_claim_button

PHONE_RE = re.compile(r"^\+?998\d{9}$")

def register(bot, db):
    # --- Entry buttons ---
    @bot.message_handler(func=lambda m: m.text in ["🚕 Taksi chaqirish", "📦 Pochta yuborish"])
    def passenger_entry(m):
        role = db.get_user_role(m.from_user.id)
        if role == "driver":
            safe_send_message(bot, m.chat.id,
                              "❌ Uzr, bu tugma yo'lovchilar uchun. Siz haydovchi bo'lib ro'yxatdan o'tgansiz.\n"
                              "Agar yo'lovchi bo'lsangiz boshqa akkauntdan kirib ko'ring.", reply_markup=main_menu_kb())
            return
        req_type = "taxi" if m.text.startswith("🚕") else "mail"
        db.set_state(m.from_user.id, "p_name", {"type": req_type})
        safe_send_message(bot, m.chat.id, "✍️ Ismingizni kiriting:", reply_markup=types.ReplyKeyboardRemove())

    @bot.message_handler(func=lambda m: m.text == "🔙 Ortga")
    def back_to_menu(m):
        db.clear_state(m.from_user.id)
        safe_send_message(bot, m.chat.id, "🔝 Bosh menyu", reply_markup=main_menu_kb())

    # --- Name step ---
    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "p_name")
    def handle_name(m):
        name = (m.text or "").strip()
        if len(name) < 4:
            safe_send_message(bot, m.chat.id, "❗ Ism qisqa. Iltimos, kamida 4 ta harf kiriting:")
            return
        state, data = db.get_state(m.from_user.id)
        data["user_name"] = name
        db.set_state(m.from_user.id, "p_direction", data)
        safe_send_message(bot, m.chat.id, "🧭 Yo'nalishni tanlang:", reply_markup=direction_kb())

    # --- Direction step ---
    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "p_direction")
    def handle_direction(m):
        txt = (m.text or "").strip()
        if txt == "🔙 Ortga":
            db.clear_state(m.from_user.id)
            safe_send_message(bot, m.chat.id, "🔝 Bosh menyu", reply_markup=main_menu_kb())
            return
        if txt not in ["➡️ Toshkentdan > Namanganga", "⬅️ Namangandan > Toshkentga"]:
            safe_send_message(bot, m.chat.id, "Iltimos, tugmalardan birini tanlang 👇", reply_markup=direction_kb())
            return
        state, data = db.get_state(m.from_user.id)
        if txt.startswith("➡️"):
            data["direction"] = "toshkent_namangan"
            data["from_region"] = "Toshkent"
            data["to_region"] = "Namangan"
            db.set_state(m.from_user.id, "p_from_district", data)
            safe_send_message(bot, m.chat.id, "📍 Qayerdan ketasiz? (Toshkent tumani):",
                              reply_markup=types.ReplyKeyboardRemove())
            safe_send_message(bot, m.chat.id, "Tanlang:", reply_markup=districts_inline("toshkent", prefix="p_from"))
        else:
            data["direction"] = "namangan_toshkent"
            data["from_region"] = "Namangan"
            data["to_region"] = "Toshkent"
            db.set_state(m.from_user.id, "p_from_district", data)
            safe_send_message(bot, m.chat.id, "📍 Qayerdan ketasiz? (Namangan tumani):",
                              reply_markup=types.ReplyKeyboardRemove())
            safe_send_message(bot, m.chat.id, "Tanlang:", reply_markup=districts_inline("namangan", prefix="p_from"))

    # steps continue in callbacks (district picks)
