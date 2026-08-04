"""
PythonAnywhere uchun WSGI konfiguratsiya fayli — NAMUNA.

Bu fayl loyihada shunchaki saqlanadi; PythonAnywhere uni o'zi o'qimaydi.
Quyidagi mazmunni Web tab → "Code" bo'limidagi WSGI configuration file
(/var/www/<FOYDALANUVCHI>_pythonanywhere_com_wsgi.py) ichiga
to'liq nusxalang — u yerdagi eski mazmunni o'chirib tashlang.

<FOYDALANUVCHI> o'rniga o'z PythonAnywhere login'ingizni yozing.
"""

import os
import sys

# --- 1) Loyiha papkasini Python yo'liga qo'shamiz ---
path = '/home/<FOYDALANUVCHI>/Swimming_pool'
if path not in sys.path:
    sys.path.insert(0, path)

# --- 2) .env ni o'qiymiz ---
# manage.py orqali ishlaganda buni settings.py o'zi qiladi, lekin web ilova
# boshqa ish papkasidan ishga tushishi mumkin, shuning uchun aniq yo'l beramiz.
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(path, '.env'))

# --- 3) Django sozlamalari moduli ---
os.environ['DJANGO_SETTINGS_MODULE'] = 'core.settings'

# --- 4) WSGI ilovasi ---
from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
