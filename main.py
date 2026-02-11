# main.py
# Run file (minimal)
import telebot
from config import BOT_TOKEN, DB_PATH
from database.database import Database

from users.text_handlers import register as register_users
from passanger.text_handler import register as register_passenger_text
from passanger.callbacks import register as register_passenger_callbacks
from driver.text_handlers import register as register_driver_text
from driver.callbacks import register as register_driver_callbacks
from admin.text_handlers import register as register_admin_text
from admin.callbacks import register as register_admin_callbacks





def main():
    db = Database(DB_PATH)
    bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None, threaded=True)

    # register modules
    register_users(bot, db)
    register_passenger_text(bot, db)
    register_passenger_callbacks(bot, db)
    register_driver_text(bot, db)
    register_driver_callbacks(bot, db)
    register_admin_text(bot, db)
    register_admin_callbacks(bot, db)



    print("Bot is running...")
    bot.infinity_polling(skip_pending=True, timeout=60, long_polling_timeout=60)

if __name__ == "__main__":
    main()
