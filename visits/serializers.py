from decimal import Decimal
from rest_framework import serializers
from visits.models import Visit, VisitExtraItem
from pool_config.models import ExtraItemCatalog


class VisitExtraItemSerializer(serializers.ModelSerializer):
    item_id = serializers.UUIDField(write_only=True)
    item_name = serializers.CharField(source='item.name', read_only=True)

    class Meta:
        model = VisitExtraItem
        fields = ['id', 'item_id', 'item_name', 'quantity', 'subtotal']
        read_only_fields = ['id', 'subtotal']


class CreateVisitSerializer(serializers.Serializer):
    num_people = serializers.IntegerField(min_value=1)
    male_count = serializers.IntegerField(min_value=0, default=0)
    female_count = serializers.IntegerField(min_value=0, default=0)
    base_price = serializers.DecimalField(max_digits=12, decimal_places=2) # 1 kishi uchun narx
    extra_items = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=[]
    ) # Masalan: [{"item_id": "uuid", "quantity": 2}]

    # --- Chegirma (ixtiyoriy) ---
    # Foiz yoki aniq summa kiritiladi. Ikkalasi berilsa foiz ustunlik qiladi.
    discount_percent = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=100, default=0)
    discount_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, default=0)
    discount_reason = serializers.CharField(max_length=120, required=False, allow_blank=True, default='')

    def validate(self, attrs):
        """Erkak + ayol soni jami odam sonidan oshib ketmasligi kerak.
        (Jinsi ko'rsatilmagan tashriflar uchun 0/0 qoldirish mumkin.)"""
        num_people = attrs.get('num_people') or 0
        male = attrs.get('male_count') or 0
        female = attrs.get('female_count') or 0
        if male + female > num_people:
            raise serializers.ValidationError({
                'male_count': (
                    f"Erkak ({male}) va ayol ({female}) soni jami "
                    f"{male + female} ta bo'lib, umumiy odam sonidan ({num_people}) oshib ketdi."
                )
            })

        # Chegirma berilgan bo'lsa — sababi majburiy (admin nazorati uchun).
        has_discount = (attrs.get('discount_percent') or 0) > 0 or (attrs.get('discount_amount') or 0) > 0
        if has_discount and not (attrs.get('discount_reason') or '').strip():
            raise serializers.ValidationError({
                'discount_reason': "Chegirma berilganda uning sababini kiritish shart."
            })
        return attrs


class VisitDetailSerializer(serializers.ModelSerializer):
    extra_items = VisitExtraItemSerializer(many=True, read_only=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Visit
        fields = ['id', 'shift', 'worker', 'num_people', 'male_count', 'female_count',
                  'entry_time', 'base_price', 'extra_items',
                  'discount_amount', 'discount_percent', 'discount_reason',
                  'subtotal', 'total']