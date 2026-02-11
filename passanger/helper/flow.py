# passanger/helper/flow.py
def build_request_group_text(data: dict, request_id: int) -> str:
    # Guruhga yuboriladigan xabar shabloni
    if data["type"] == "taxi":
        return (
            "Yangi mijoz bor! 🔔\n\n"
            f"📍 Qayerdan: {data['from_region']} ({data['from_district']})\n"
            f"📍 Qayerga: {data['to_region']} ({data['to_district']})\n"
            f"👥 Yo‘lovchilar: {data.get('passengers_count')} kishi\n"
            f"🆔 Buyurtma: T{request_id}"
        )
    else:
        return (
            "Yangi pochta bor! 🔔\n\n"
            f"📍 Qayerdan: {data['from_region']} ({data['from_district']})\n"
            f"📍 Qayerga: {data['to_region']} ({data['to_district']})\n"
            f"👥 Izoh: {data.get('mail_note')}\n"
            f"🆔 Buyurtma: P{request_id}"
        )
