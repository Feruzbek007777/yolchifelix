# driver/callbacks.py
import re
from telebot import types
from utils.safe_telegram import safe_send_message
from keyboards.inline.inline import confirm_offer_button
from config import DRIVERS_GROUP_ID

PRICE_RE = re.compile(r"^(\d{4,9})(?:\s*[|,]\s*(\d{1,2}:\d{2}))?$")

def register(bot, db):
    # Driver claims a request in group
    @bot.callback_query_handler(func=lambda c: c.data.startswith("claim:"))
    def claim(c):
        parts=c.data.split(":")
        _, req_type, req_id_s = parts
        req_id=int(req_id_s)
        tg_id=c.from_user.id

        drv = db.get_driver(tg_id)
        if not drv:
            bot.answer_callback_query(c.id, "❗ Avval haydovchi bo'lib ro'yxatdan o'ting.")
            return

        req = db.get_request(req_id)
        if not req or req["status"] != "new":
            bot.answer_callback_query(c.id, "⚠️ Buyurtma yopilgan yoki topilmadi.")
            return

        bot.answer_callback_query(c.id, "✅ Qabul qilindi. Narx kiriting.")
        # ask price in private
        db.set_state(tg_id, "d_price", {"request_id": req_id})
        safe_send_message(bot, tg_id,
                          "💰 Narx kiritingiz (so'mda)\nNamuna: 50000\n"
                          "Ixtiyoriy: `50000 | 14:30` (jo'nash vaqti)",
                          parse_mode="Markdown")

    @bot.message_handler(func=lambda m: db.get_state(m.from_user.id)[0] == "d_price")
    def price_step(m):
        txt=(m.text or "").strip()
        match = PRICE_RE.match(txt)
        if not match:
            safe_send_message(bot, m.chat.id, "❗ Format xato. Namuna: 50000 yoki 50000 | 14:30")
            return
        price=int(match.group(1))
        depart_time=match.group(2)

        state,data=db.get_state(m.from_user.id)
        req_id=data["request_id"]
        req=db.get_request(req_id)
        if not req:
            safe_send_message(bot, m.chat.id, "⚠️ Buyurtma topilmadi.")
            db.clear_state(m.from_user.id)
            return

        offer_id=db.create_offer(req_id, m.from_user.id, price, depart_time)
        db.increment_driver_offer(m.from_user.id, accepted=False)
        db.clear_state(m.from_user.id)

        safe_send_message(bot, m.chat.id, "✅ Taklifingiz yuborildi!\nYo'lovchidan javob kutilmoqda...")

        # send offer to passenger
        drv=db.get_driver(m.from_user.id)
        driver_name = drv["name"] or (m.from_user.first_name or "Haydovchi")
        car = ""
        if drv["car_model"] or drv["car_plate"]:
            car = f"🚗 Mashina: {(drv['car_model'] or '').strip()} {(drv['car_plate'] or '').strip()}".strip()

        msg = (
            "💬 Yangi taklif!\n\n"
            f"👤 Haydovchi: {driver_name}\n"
            + (car + "\n" if car else "")
            + (f"🕐 Jo'nash vaqti: {depart_time}\n" if depart_time else "")
            + f"💰 Narxi: {price} so'm"
        )
        safe_send_message(bot, req["tg_id"], msg, reply_markup=confirm_offer_button(offer_id))

    # Passenger confirms offer
    @bot.callback_query_handler(func=lambda c: c.data.startswith("confirm_offer:"))
    def confirm_offer(c):
        offer_id=int(c.data.split(":")[1])
        offer=db.get_offer(offer_id)
        if not offer:
            bot.answer_callback_query(c.id, "⚠️ Taklif topilmadi.")
            return
        req=db.get_request(offer["request_id"])
        if not req:
            bot.answer_callback_query(c.id, "⚠️ Buyurtma topilmadi.")
            return
        if c.from_user.id != req["tg_id"]:
            bot.answer_callback_query(c.id, "❌ Bu taklif sizga tegishli emas.")
            return
        if offer["status"] != "pending":
            bot.answer_callback_query(c.id, "⚠️ Bu taklif allaqachon ko'rib chiqilgan.")
            return

        # accept offer, close request, reject other offers (simple: not implemented fully)
        db.set_offer_status(offer_id, "accepted")
        db.close_request(req["id"])
        db.increment_driver_offer(offer["driver_tg_id"], accepted=True)

        drv=db.get_driver(offer["driver_tg_id"])
        driver_name = drv["name"] or "Haydovchi"
        driver_phone = drv["phone"]

        # message to driver
        if req["type"] == "taxi":
            to_driver = (
                "✅ YANGI MIJOZ!\n\n"
                f"📱 Tel: {req['phone']}\n\n"
                f"📍 Qaerdan: {req['from_region']} ({req['from_district']})\n"
                f"📍 Qayerga: {req['to_region']} ({req['to_district']})\n"
                f"👥 Yo'lovchi soni: {req['passengers_count']}\n"
                f"💰 Narx: {offer['price']} so'm\n\n"
                "Bog'lanib batafsil ma'lumot olishingiz mumkin."
            )
        else:
            to_driver = (
                "✅ YANGI MIJOZ!\n\n"
                f"📱 Tel: {req['phone']}\n\n"
                f"📍 Qaerdan: {req['from_region']} ({req['from_district']})\n"
                f"📍 Qayerga: {req['to_region']} ({req['to_district']})\n"
                f"👥 Izoh: {req['mail_note']}\n"
                f"💰 Narx: {offer['price']} so'm\n\n"
                "Bog'lanib batafsil ma'lumot olishingiz mumkin."
            )

        safe_send_message(bot, offer["driver_tg_id"], to_driver)

        # message to passenger
        safe_send_message(bot, req["tg_id"],
                          "✅ Siz Tasdiqlash tugmasini bosdingiz. Endi haydovchi bilan bog'lanib, batafsil kelishib olishingiz mumkin.\n\n"
                          f"📱 Haydovchi raqami: {driver_phone}\n"
                          f"👤 Haydovchi: {driver_name}")

        bot.answer_callback_query(c.id, "✅ Tasdiqlandi!")
