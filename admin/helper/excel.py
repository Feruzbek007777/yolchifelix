# admin/helper/excel.py
import io
from openpyxl import Workbook
from openpyxl.utils import get_column_letter


def build_excel(db):
    rows = db.export_users()

    wb = Workbook()
    ws = wb.active
    ws.title = "Users"

    headers = ["tg_name", "tg_username", "role", "tg_id", "driver_id", "created_at"]
    ws.append(headers)

    for r in rows:
        ws.append([
            r["tg_name"] if r["tg_name"] is not None else "NULL",
            r["tg_username"] if r["tg_username"] is not None else "NULL",
            r["role"] if r["role"] is not None else "NULL",
            r["tg_id"],
            r["driver_code"] if r["driver_code"] is not None else "NULL",
            r["created_at"]
        ])

    # column width auto
    for col in range(1, len(headers) + 1):
        letter = get_column_letter(col)
        max_len = 10
        for cell in ws[letter]:
            val = "" if cell.value is None else str(cell.value)
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[letter].width = min(max_len + 2, 45)

    bio = io.BytesIO()
    wb.save(bio)
    bio.name = "bot_users.xlsx"
    bio.seek(0)
    return bio
