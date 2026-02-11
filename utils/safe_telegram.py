# utils/safe_telegram.py
import time
from telebot.apihelper import ApiTelegramException

def _sleep(sec: float):
    try:
        time.sleep(sec)
    except Exception:
        pass

def safe_send_message(bot, chat_id, text, **kwargs):
    for i in range(3):
        try:
            return bot.send_message(chat_id, text, **kwargs)
        except ApiTelegramException as e:
            # flood control / temporary
            _sleep(1.5 + i)
    return None

def safe_edit_message(bot, chat_id, message_id, text, **kwargs):
    for i in range(3):
        try:
            return bot.edit_message_text(text, chat_id, message_id, **kwargs)
        except ApiTelegramException:
            _sleep(1.5 + i)
    return None

def safe_send_document(bot, chat_id, document, **kwargs):
    for i in range(3):
        try:
            return bot.send_document(chat_id, document, **kwargs)
        except ApiTelegramException:
            _sleep(2 + i)
    return None

def delayed(seconds: float):
    def deco(fn):
        def wrapper(*args, **kwargs):
            _sleep(seconds)
            return fn(*args, **kwargs)
        return wrapper
    return deco
