# passanger/callbacks.py
from telebot import types
from keyboards.inline.inline import districts_inline
from keyboards.default.main_menu import passengers_kb, phone_kb, main_menu_kb
from utils.safe_telegram import safe_send_message
from .helper.flow import build_request_group_text
from keyboards.inline.inline import group_claim_button, confirm_offer_button
from config import DRIVERS_GROUP_ID
import re

PHONE_RE = re.compile(r"^\+?998\d{9}$")

def register(bot, db):
    # From district
    @bot.callback_query_handler(func=lambda c: c.data.startswith("p_from:"))
    def pick_from(c):
        tg_id = c.from_user.id
        state, data = db.get_state(tg_id)
        if state != "p_from_district":
            bot.answer_callback_query(c.id, "⚠️ Bu oynacha eskirib qolgan.")
            return
        choice = c.data.split(":",1)[1]
        if choice == "__back__":
            db.set_state(tg_id, "p_direction", data)
            bot.answer_callback_query(c.id, "🔙 Ortga")
            safe_send_message(bot, c.message.chat.id, "🧭 Yo'nalishni tanlang:", reply_markup=__import__("keyboards.default.main_menu", fromlist=["direction_kb"]).direction_kb())
            return
        data["from_district"] = choice
        # show confirmation
        bot.answer_callback_query(c.id, f"✅ Tanlandi: {choice}")
        # next: to district list based on direction
        db.set_state(tg_id, "p_to_district", data)
        region = "namangan" if data["to_region"] == "Namangan" else "toshkent"
        safe_send_message(bot, c.message.chat.id, f"📍 Qayerga borasiz? ({data['to_region']} tumani):")
        safe_send_message(bot, c.message.chat.id, "Tanlang:", reply_markup=districts_inline(region, prefix="p_to"))

    # To district
    @bot.callback_query_handler(func=lambda c: c.data.startswith("p_to:"))
    def pick_to(c):
        tg_id = c.from_user.id
        state, data = db.get_state(tg_id)
        if state != "p_to_district":
            bot.answer_callback_query(c.id, "⚠️ Bu oynacha eskirib qolgan.")
            return
        choice = c.data.split(":",1)[1]
        if choice == "__back__":
            # go back to from list
            db.set_state(tg_id, "p_from_district", data)
            bot.answer_callback_query(c.id, "🔙 Ortga")
            region = "toshkent" if data["from_region"] == "Toshkent" else "namangan"
            safe_send_message(bot, c.message.chat.id, f"📍 Qayerdan ketasiz? ({data['from_region']} tumani):")
            safe_send_message(bot, c.message.chat.id, "Tanlang:", reply_markup=districts_inline(region, prefix="p_from"))
            return
        data["to_district"] = choice
        bot.answer_callback_query(c.id, f"✅ Tanlandi: {choice}")
        safe_send_message(bot, c.message.chat.id,
                          f"✅ Siz {data['from_region']} ({data['from_district']}) dan, {data['to_region']} ({data['to_district']}) ga borishni tanladingiz.")
        if data["type"] == "taxi":
            db.set_state(tg_id, "p_passengers", data)
            safe_send_message(bot, c.message.chat.id, "👥 Yo'lovchilar soni qancha?", reply_markup=passengers_kb())
        else:
            db.set_state(tg_id, "p_mail_note", data)
            safe_send_message(bot, c.message.chat.id,
                              "📦 Pochta haqida ma'lumot bering.\nNamuna: 10 kglik yuk bor yoki 40 cmli tovar bor kabi.",
                              reply_markup=types.ReplyKeyboardRemove())

    # passengers count
    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "p_passengers")
    def passengers_step(m):
        txt=(m.text or "").strip()
        if txt=="🔙 Ortga":
            state,data=db.get_state(m.from_user.id)
            # go back to to_district
            db.set_state(m.from_user.id, "p_to_district", data)
            region = "namangan" if data["to_region"] == "Namangan" else "toshkent"
            safe_send_message(bot, m.chat.id, f"📍 Qayerga borasiz? ({data['to_region']} tumani):")
            safe_send_message(bot, m.chat.id, "Tanlang:", reply_markup=districts_inline(region, prefix="p_to"))
            return
        if txt not in ["1","2","3","4","5+"]:
            safe_send_message(bot, m.chat.id, "Iltimos, tugmalardan tanlang 👇", reply_markup=passengers_kb())
            return
        state,data=db.get_state(m.from_user.id)
        data["passengers_count"] = 5 if txt=="5+" else int(txt)
        db.set_state(m.from_user.id, "p_phone", data)
        safe_send_message(bot, m.chat.id, "📱 Telefon raqamingiz?\nNamuna: +998901234567", reply_markup=phone_kb())

    # mail note
    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "p_mail_note")
    def mail_note_step(m):
        note=(m.text or "").strip()
        if len(note) < 5:
            safe_send_message(bot, m.chat.id, "❗ Izoh juda qisqa. Biroz batafsil yozing:")
            return
        state,data=db.get_state(m.from_user.id)
        data["mail_note"] = note
        db.set_state(m.from_user.id, "p_phone", data)
        safe_send_message(bot, m.chat.id, "📱 Telefon raqamingiz?\nNamuna: +998901234567", reply_markup=phone_kb())

    # phone step: contact
    @bot.message_handler(content_types=['contact'], func=lambda m: db.get_state(m.from_user.id)[0] == "p_phone")
    def phone_contact(m):
        phone = m.contact.phone_number
        if not phone.startswith("+"):
            phone = "+" + phone
        _finish_request(bot, db, m.chat.id, m.from_user.id, phone)

    # phone step: manual
    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "p_phone")
    def phone_manual(m):
        txt=(m.text or "").strip().replace(" ","")
        if txt=="🔙 Ortga":
            # go back
            state,data=db.get_state(m.from_user.id)
            if data["type"]=="taxi":
                db.set_state(m.from_user.id, "p_passengers", data)
                safe_send_message(bot, m.chat.id, "👥 Yo'lovchilar soni qancha?", reply_markup=__import__("keyboards.default.main_menu", fromlist=["passengers_kb"]).passengers_kb())
            else:
                db.set_state(m.from_user.id, "p_mail_note", data)
                safe_send_message(bot, m.chat.id, "📦 Pochta haqida ma'lumot bering:", reply_markup=types.ReplyKeyboardRemove())
            return
        if not PHONE_RE.match(txt):
            safe_send_message(bot, m.chat.id, "❗ Raqam xato. Namuna: +998901234567")
            return
        if not txt.startswith("+"):
            txt="+"+txt
        _finish_request(bot, db, m.chat.id, m.from_user.id, txt)

def _finish_request(bot, db, chat_id, tg_id, phone):
    state,data = db.get_state(tg_id)
    data["tg_id"]=tg_id
    data["phone"]=phone
    # user role set passenger if empty
    db.set_user_role_if_empty(tg_id, "passenger")
    req_id = db.create_request(data)
    db.clear_state(tg_id)

    # send to group
    group_text = build_request_group_text(data, req_id)
    bot.send_message(DRIVERS_GROUP_ID, group_text, reply_markup=group_claim_button(data["type"], req_id))

    safe_send_message(bot, chat_id,
        "✅ So'rovingiz haydovchilarga yuborildi.\n\n"
        "Birozdan so'ng sizga bir nechta takliflar yuboriladi.\n"
        "Birinchi taklif odatda 30 soniya ichida shu botga keladi.\n"
        "Botni tark etmang. O'zingizga eng maqul birini tanlang.",
        reply_markup=main_menu_kb()
    )
