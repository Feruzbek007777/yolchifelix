from keyboards.default.main_menu import main_menu_kb
from utils.safe_telegram import safe_send_message
from keyboards.default.main_menu import phone_kb
from telebot import types

WELCOME_TEXT = "👋 Xush kelibsiz!\n\nNima qilmoqchisiz?"

def register(bot, db):
    @bot.message_handler(commands=['start'])
    def start(m):
        parts = (m.text or "").split(maxsplit=1)
        payload = parts[1].strip() if len(parts) > 1 else None

        db.touch_user(
            m.from_user.id,
            tg_name=m.from_user.first_name,
            tg_username=(m.from_user.username or None)
        )

        # ✅ claim payload bo'lsa
        if payload and payload.startswith("claim_"):
            try:
                req_id = int(payload.split("_", 1)[1])
            except:
                db.clear_state(m.from_user.id)
                safe_send_message(bot, m.chat.id, WELCOME_TEXT, reply_markup=main_menu_kb())
                return

            # user driver ro'yxatdan o'tganmi?
            drv = db.get_driver(m.from_user.id)
            if drv:
                db.set_state(m.from_user.id, "d_price", {"request_id": req_id})
                safe_send_message(bot, m.chat.id,
                                  "💰 Narx kiritingiz (so'mda)\nNamuna: 50000\n"
                                  "Ixtiyoriy: `50000 | 14:30` (jo'nash vaqti)",
                                  parse_mode="Markdown")
                return

            # driver bo'lmasa: pending qilib qo'yamiz
            db.set_state(m.from_user.id, "d_pending_claim", {"request_id": req_id})
            kb = types.InlineKeyboardMarkup().add(
                types.InlineKeyboardButton("✅ Haydovchi bo'lib ro'yxatdan o'tish", callback_data="driver_register")
            )
            safe_send_message(bot, m.chat.id,
                              "❗ Buyurtmani olish uchun avval haydovchi bo'lib ro'yxatdan o'ting.\n"
                              "Raqamingizni kiritsangiz bo'ldi — keyin narx menyusi avtomatik chiqadi.",
                              reply_markup=kb)
            return

        # oddiy start
        db.clear_state(m.from_user.id)
        safe_send_message(bot, m.chat.id, WELCOME_TEXT, reply_markup=main_menu_kb())
