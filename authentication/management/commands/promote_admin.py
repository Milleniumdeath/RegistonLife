"""Foydalanuvchini email bo'yicha admin/worker roliga o'tkazadi.

Tizimga kirish faqat Google orqali bo'lgani uchun admin yaratadigan UI yo'q:
kerakli odam avval sayt orqali Google bilan kiradi (roli `user` bo'ladi),
keyin shu buyruq bilan roli ko'tariladi.

Foydalanish:
    python manage.py promote_admin admin@example.com
    python manage.py promote_admin xodim@example.com --role worker
    python manage.py promote_admin --list
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from authentication.models import UserRole

User = get_user_model()


class Command(BaseCommand):
    help = "Foydalanuvchiga admin (yoki worker) rolini beradi."

    def add_arguments(self, parser):
        parser.add_argument('email', nargs='?', help="Foydalanuvchi email manzili")
        parser.add_argument(
            '--role',
            default=UserRole.ADMIN,
            choices=[UserRole.ADMIN, UserRole.WORKER, UserRole.USER],
            help="Beriladigan rol (sukut bo'yicha: admin)",
        )
        parser.add_argument(
            '--list',
            action='store_true',
            help="Mavjud admin va ishchilar ro'yxatini ko'rsatadi",
        )

    def handle(self, *args, **options):
        if options['list']:
            return self._list_staff()

        email = (options['email'] or '').strip()
        if not email:
            raise CommandError(
                "Email kiritilmadi. Namuna: python manage.py promote_admin siz@gmail.com"
            )

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            known = User.objects.order_by('email').values_list('email', flat=True)[:10]
            hint = "\n  ".join(known) or "(hozircha bitta ham foydalanuvchi yo'q)"
            raise CommandError(
                f"'{email}' topilmadi. Bu odam avval sayt orqali Google bilan "
                f"kirishi kerak.\nBazadagi emaillar:\n  {hint}"
            )

        role = options['role']
        user.role = role
        # /admin/ paneliga kirish faqat admin uchun ochiladi.
        user.is_staff = (role == UserRole.ADMIN)
        user.save(update_fields=['role', 'is_staff'])

        self.stdout.write(self.style.SUCCESS(
            f"OK: {user.email} → rol '{role}', is_staff={user.is_staff}"
        ))

    def _list_staff(self):
        staff = User.objects.exclude(role=UserRole.USER).order_by('role', 'email')
        if not staff:
            self.stdout.write("Admin/ishchi yo'q.")
            return
        for user in staff:
            self.stdout.write(f"  {user.role:<7} {user.email}")
