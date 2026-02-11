# keyboards/inline/inline.py
from telebot import types
from keyboards.inline.cities import TASHKENT_DISTRICTS, NAMANGAN_DISTRICTS
from config import BOT_USERNAME


def districts_inline(region: str, prefix: str):
    """
    region: "namangan" | "toshkent"
    prefix: "p_from" | "p_to" ...
    callback_data: f"{prefix}:{district}"
    back: f"{prefix}:__back__"
    """
    items = NAMANGAN_DISTRICTS if region == "namangan" else TASHKENT_DISTRICTS

    kb = types.InlineKeyboardMarkup(row_width=2)  # ✅ 2 ustun
    buttons = [types.InlineKeyboardButton(t, callback_data=f"{prefix}:{t}") for t in items]
    kb.add(*buttons)
    kb.add(types.InlineKeyboardButton("🔙 Ortga", callback_data=f"{prefix}:__back__"))
    return kb


def group_claim_button(req_type: str, req_id: int):
    """
    Oldin callback edi -> endi URL deep-link.
    User botni ochmagan bo'lsa ham bosganda bot ochiladi va /start payload keladi.
    """
    kb = types.InlineKeyboardMarkup()
    url = f"https://t.me/{BOT_USERNAME}?start=claim_{req_id}"
    kb.add(types.InlineKeyboardButton("Qabul qilish ✅", url=url))
    return kb


def confirm_offer_button(offer_id: int):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"confirm_offer:{offer_id}"))
    return kb


def admin_driver_edit_buttons(driver_tg_id: int):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("👤 Ism", callback_data=f"admin_set:name:{driver_tg_id}"),
        types.InlineKeyboardButton("🚗 Rusum", callback_data=f"admin_set:car_model:{driver_tg_id}"),
    )
    kb.add(types.InlineKeyboardButton("🔢 Davlat raqami", callback_data=f"admin_set:car_plate:{driver_tg_id}"))
    return kb



def driver_go_group_button(url: str):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("👥 Guruhga o'tish", url=url))
    return kb
