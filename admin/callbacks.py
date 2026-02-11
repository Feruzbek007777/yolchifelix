# admin/callbacks.py
from telebot import types
from utils.safe_telegram import safe_send_message
from config import ADMIN_IDS

def register(bot, db):
    @bot.callback_query_handler(func=lambda c: c.data.startswith("admin_set:"))
    def admin_set(c):
        if c.from_user.id not in ADMIN_IDS:
            bot.answer_callback_query(c.id, "❌ Ruxsat yo'q.")
            return
        _, field, driver_tg_id = c.data.split(":")
        driver_tg_id = int(driver_tg_id)
        db.set_admin_state(c.from_user.id, "a_set_field", {"field": field, "driver_tg_id": driver_tg_id})
        bot.answer_callback_query(c.id, "✍️ Kiriting")
        label = {"name":"Ism", "car_model":"Mashina rusumi", "car_plate":"Davlat raqami"}[field]
        safe_send_message(bot, c.message.chat.id, f"✍️ {label} kiriting:")

    @bot.message_handler(func=lambda m: m.from_user.id in ADMIN_IDS and db.get_admin_state(m.from_user.id)[0] == "a_set_field")
    def admin_set_field_text(m):
        state, data = db.get_admin_state(m.from_user.id)
        field = data["field"]
        driver_tg_id = data["driver_tg_id"]
        value = (m.text or "").strip()
        if len(value) < 2:
            safe_send_message(bot, m.chat.id, "❗ Juda qisqa. Qayta kiriting:")
            return
        db.update_driver_field(driver_tg_id, field, value)
        db.set_admin_state(m.from_user.id, None, {})
        safe_send_message(bot, m.chat.id, "✅ Qabul qilindi va saqlandi.")
