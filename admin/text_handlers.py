# admin/text_handlers.py
from telebot import types
from keyboards.default.main_menu import admin_menu_kb, main_menu_kb
from utils.safe_telegram import safe_send_message
from config import ADMIN_IDS
from .helper.excel import build_excel
from .helper.stats import format_stats

def register(bot, db):
    @bot.message_handler(commands=['admin'])
    def admin_entry(m):
        if m.from_user.id not in ADMIN_IDS:
            return
        db.set_admin_state(m.from_user.id, None, {})
        safe_send_message(bot, m.chat.id, "🔐 Admin panel", reply_markup=admin_menu_kb())

    @bot.message_handler(func=lambda m: m.text == "🔙 Chiqish")
    def admin_exit(m):
        if m.from_user.id not in ADMIN_IDS:
            return
        db.set_admin_state(m.from_user.id, None, {})
        safe_send_message(bot, m.chat.id, "✅ Chiqildi", reply_markup=main_menu_kb())

    @bot.message_handler(func=lambda m: m.from_user.id in ADMIN_IDS and m.text == "🆔 ID")
    def admin_id(m):
        db.set_admin_state(m.from_user.id, "a_find_driver", {})
        safe_send_message(bot, m.chat.id, "🆔 Haydovchi ID kiriting (masalan: H1):", reply_markup=types.ReplyKeyboardRemove())

    @bot.message_handler(func=lambda m: m.from_user.id in ADMIN_IDS and db.get_admin_state(m.from_user.id)[0] == "a_find_driver")
    def admin_id_lookup(m):
        code=(m.text or "").strip().upper()
        drv = db.find_driver_by_code(code)
        if not drv:
            safe_send_message(bot, m.chat.id, "❌ Haydovchi topilmadi. Qayta kiriting:")
            return
        text = (
            f"✅ Haydovchi topildi!\n\n"
            f"🆔 ID: {drv['code']}\n"
            f"👤 User: {drv['tg_id']}\n"
            f"📱 Raqam: {drv['phone']}\n"
            f"🧾 Takliflar: {drv['offers_count']} ta\n"
            f"✅ Tasdiqlangan: {drv['accepted_count']} ta\n"
        )
        if drv["name"]:
            text += f"👤 Ism: {drv['name']}\n"
        if drv["car_model"]:
            text += f"🚗 Rusum: {drv['car_model']}\n"
        if drv["car_plate"]:
            text += f"🔢 Raqam: {drv['car_plate']}\n"
        from keyboards.inline.inline import admin_driver_edit_buttons
        safe_send_message(bot, m.chat.id, text, reply_markup=admin_driver_edit_buttons(drv["tg_id"]))
        db.set_admin_state(m.from_user.id, None, {})
        safe_send_message(bot, m.chat.id, "Admin menyu", reply_markup=admin_menu_kb())

    @bot.message_handler(func=lambda m: m.from_user.id in ADMIN_IDS and m.text == "📊 Statistika")
    def admin_stats(m):
        stats = db.stats()
        safe_send_message(bot, m.chat.id, format_stats(stats), reply_markup=admin_menu_kb())

    @bot.message_handler(func=lambda m: m.from_user.id in ADMIN_IDS and m.text == "📥 Excel")
    def admin_excel(m):
        safe_send_message(bot, m.chat.id, "📥 Excel fayl tayyorlanmoqda... (5s)", reply_markup=types.ReplyKeyboardRemove())
        from utils.safe_telegram import delayed, safe_send_document
        import io
        @delayed(5)
        def send():
            bio = build_excel(db)
            bio.seek(0)
            safe_send_document(bot, m.chat.id, bio, visible_file_name="bot_users.xlsx")
            safe_send_message(bot, m.chat.id, "✅ Tayyor!", reply_markup=admin_menu_kb())
        send()
