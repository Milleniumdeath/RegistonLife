from decimal import Decimal, ROUND_HALF_UP
from bookings.models import PricingRule, DayType

# Narx qoidasi topilmaganda ishlatiladigan standart narx
DEFAULT_PRICE_PER_PERSON = Decimal('30000.00')
ADVANCE_RATE = Decimal('0.10')  # 10% avans


def calculate_booking_price(booking_date, num_people, duration_hours=1):
    """
    Kiritilgan sana va odam soniga qarab dinamik narxni hisoblaydi.
    Barcha hisob-kitob Decimal'da olib boriladi (pul aniqligi uchun).
    """
    # 1. Haftaning qaysi kuni ekanligini aniqlaymiz (5 va 6 -> Shanba va Yakshanba)
    weekday = booking_date.weekday()
    day_type = DayType.WEEKEND if weekday in [5, 6] else DayType.WEEKDAY

    # 2. Bazadan ushbu kun uchun faol bo'lgan narx qoidasini olamiz
    rule = PricingRule.objects.filter(day_type=day_type, is_active=True).first()
    price_per_person = rule.price_per_person_per_hour if rule else DEFAULT_PRICE_PER_PERSON

    # 3. Hisoblash: Odam soni * Soat * Birlik narx
    total_amount = (price_per_person * num_people * duration_hours)
    advance_amount = (total_amount * ADVANCE_RATE).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    return {
        'total_amount': total_amount,
        'advance_amount': advance_amount,
        'price_per_person': price_per_person,
    }