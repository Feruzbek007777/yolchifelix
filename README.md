# YolchiVoy Taksi Bot

## Stack
- Python 3.13
- pyTelegramBotAPI
- SQLite (sqlite3)
- openpyxl (Excel uchun)

## O'rnatish
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Sozlash
`config.py` ichida:
- `BOT_TOKEN`
- `ADMIN_IDS`
- `DRIVERS_GROUP_ID`
- `DRIVERS_GROUP_URL`

## Ishga tushirish
```bash
python main.py
```

> Eslatma: Bot guruhga xabar yuborishi uchun u guruhda **admin** bo'lishi kerak.
