# admin/helper/stats.py
def format_stats(s: dict) -> str:
    return (
        "📊 Statistika\n\n"
        f"🚕 Bugun taksi so'rovlari: {s['taxi_today']}\n"
        f"📦 Bugun pochta so'rovlari: {s['mail_today']}\n\n"
        f"🟡 Bugun chala buyurtmalar (pending): {s['offers_pending_today']}\n"
        f"🟢 Bugun butun buyurtmalar (accepted): {s['offers_accepted_today']}\n\n"
        f"🔥 Bugungi aktivlar: {s['active_today']}\n"
        f"🗓️ Bu hafta start bosganlar: {s['started_week']}\n\n"
        f"👥 Umumiy userlar: {s['users_total']}\n"
        f"🚗 Umumiy haydovchilar: {s['drivers_total']}\n"
        f"🙋 Umumiy yo'lovchilar: {s['passengers_total']}"
    )
