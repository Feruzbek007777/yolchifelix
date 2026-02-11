# driver/text_handlers.py
import re
from telebot import types
from keyboards.default.main_menu import main_menu_kb, phone_kb
from keyboards.inline.inline import driver_go_group_button
from utils.safe_telegram import safe_send_message
from config import DRIVERS_GROUP_URL

PHONE_RE = re.compile(r"^\+?998\d{9}$")

def register(bot, db):
    @bot.message_handler(func=lambda m: m.text == "🚗 Haydovchi bo'lish")
    def driver_entry(m):
        role = db.get_user_role(m.from_user.id)
        if role == "passenger":
            safe_send_message(bot, m.chat.id,
                              "❌ Uzr, bu tugma haydovchilar uchun. Siz yo'lovchi bo'lib ro'yxatdan o'tgansiz.\n"
                              "Agar haydovchi bo'lsangiz boshqa akkauntdan kirib ko'ring.", reply_markup=main_menu_kb())
            return
        db.set_state(m.from_user.id, "d_welcome", {})
        safe_send_message(bot, m.chat.id,
                          "👋 Xush kelibsiz, haydovchi!\n\n"
                          "Bizda O'zbekiston bo'ylab barcha yo'nalishda mijoz olishingiz mumkin.\n"
                          "1 ta yo'lovchi olish narxi 5 ming so'm.\n"
                          "Avval mijoz olib ko'ring, yoqsa keyin to'lang.\n\n"
                          "Buyurtmalarni olish uchun pastdagi tugmani bosing:",
                          reply_markup=types.InlineKeyboardMarkup().add(
                              types.InlineKeyboardButton("✅ Yo'lovchi olish", callback_data="driver_register")
                          ))

    @bot.callback_query_handler(func=lambda c: c.data == "driver_register")
    def driver_register(c):
        tg_id=c.from_user.id
        # already driver?
        drv = db.get_driver(tg_id)
        if drv:
            bot.answer_callback_query(c.id, "✅ Siz ro'yxatdan o'tgansiz!")
            safe_send_message(bot, c.message.chat.id,
                              f"✅ Ro'yxatdan o'tdingiz! Sizning ID: {drv['code']}\n\n"
                              "Endi buyurtmalarni qabul qilishingiz mumkin.",
                              reply_markup=driver_go_group_button(DRIVERS_GROUP_URL))
            return
        db.set_state(tg_id, "d_phone", {})
        bot.answer_callback_query(c.id, "📱 Raqam kiriting")
        safe_send_message(bot, c.message.chat.id,
                          "📱 Yo'lovchini olish uchun avval raqam kiriting.\n"
                          "Tugmani bossangiz ham bo'ladi 👇",
                          reply_markup=phone_kb())

    @bot.message_handler(content_types=['contact'], func=lambda m: db.get_state(m.from_user.id)[0] == "d_phone")
    def d_phone_contact(m):
        phone=m.contact.phone_number
        if not phone.startswith("+"):
            phone="+"+phone
        _finish_driver(bot, db, m.chat.id, m.from_user.id, phone)

    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "d_phone")
    def d_phone_manual(m):
        txt=(m.text or "").strip().replace(" ","")
        if txt=="🔙 Ortga":
            db.clear_state(m.from_user.id)
            safe_send_message(bot, m.chat.id, "🔝 Bosh menyu", reply_markup=main_menu_kb())
            return
        if not PHONE_RE.match(txt):
            safe_send_message(bot, m.chat.id, "❗ Raqam xato. Namuna: +998901234567")
            return
        if not txt.startswith("+"):
            txt="+"+txt
        _finish_driver(bot, db, m.chat.id, m.from_user.id, txt)

def _finish_driver(bot, db, chat_id, tg_id, phone):
    # unique role
    role = db.get_user_role(tg_id)
    if role == "passenger":
        safe_send_message(bot, chat_id,
                          "❌ Siz yo'lovchi bo'lib ro'yxatdan o'tgansiz. Haydovchi bo'lib bo'lmaydi.",
                          reply_markup=main_menu_kb())
        db.clear_state(tg_id)
        return
    db.set_user_role_if_empty(tg_id, "driver")
    code = db.create_driver(tg_id, phone)
    db.clear_state(tg_id)
    safe_send_message(bot, chat_id,
                      f"✅ Ro'yxatdan o'tdingiz! Sizning ID: {code}\n\n"
                      "Endi buyurtmalarni qabul qilishingiz mumkin.",
                      reply_markup=driver_go_group_button(DRIVERS_GROUP_URL))
