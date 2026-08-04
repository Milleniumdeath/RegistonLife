# bookings/telegram_bot.py
import requests
from django.conf import settings

# settings.py fayliga TELEGRAM_BOT_TOKEN va TELEGRAM_ADMIN_CHAT_ID qo'shiladi
BOT_TOKEN = getattr(settings, 'TELEGRAM_BOT_TOKEN', '')
ADMIN_CHAT_ID = getattr(settings, 'TELEGRAM_ADMIN_CHAT_ID', '')


def send_telegram_notification(booking, message_type='NEW_BOOKING'):
    """
    Ishchilar/Adminlar guruhiga bildirishnoma yuboruvchi yordamchi funksiya
    """
    if not BOT_TOKEN or not ADMIN_CHAT_ID:
        return

    text = f"🏊‍♂️ **YANGI BRON!**\n\n" \
           f"👤 **Mijoz:** {booking.user.get_full_name() or booking.user.username}\n" \
           f"📞 **Tel:** {booking.user.phone_number or 'Kiritilmagan'}\n" \
           f"📅 **Sana:** {booking.booking_date}\n" \
           f"⏰ **Vaqt:** {booking.start_time} - {booking.end_time}\n" \
           f"👥 **Odamlar:** {booking.num_people} kishi\n" \
           f"💰 **Umumiy:** {booking.total_amount:,.0f} so'm\n" \
           f"💵 **Avans (10%):** {booking.advance_amount:,.0f} so'm\n" \
           f"📌 **Status:** {booking.status}"

    if message_type == 'RECEIPT_UPLOADED' and booking.receipt_image:
        # Rasm bilan birga xabar yuborish
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
        caption = text + "\n\n📸 *To'lov cheki skrinshot qilindi! Admin panelda ko'rib chiqing.*"

        try:
            # Rasm faylini yuboramiz
            photo_path = booking.receipt_image.path
            with open(photo_path, 'rb') as photo_file:
                requests.post(url, data={'chat_id': ADMIN_CHAT_ID, 'caption': caption, 'parse_mode': 'Markdown'},
                              files={'photo': photo_file})
        except Exception as e:
            print(f"Telegram photo error: {e}")
    else:
        # Oddiy matnli xabar
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        try:
            requests.post(url, json={'chat_id': ADMIN_CHAT_ID, 'text': text, 'parse_mode': 'Markdown'})
        except Exception as e:
            print(f"Telegram message error: {e}")