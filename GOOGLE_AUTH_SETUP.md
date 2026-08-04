# Google orqali kirishni sozlash (RegistonLife)

Ilova **faqat Google orqali** kirishga sozlangan (demo/dev rejimi olib tashlangan).
Uni ishga tushirish uchun **Google OAuth Client ID** olishingiz va `.env` fayliga
yozishingiz kerak.

> Muhim: Django 4.1+ sukut bo'yicha `Cross-Origin-Opener-Policy: same-origin` header
> qo'yadi — bu Google kirish popup'ini buzadi (oyna bo'sh chiqadi). Shuning uchun
> `core/settings.py` da `SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin-allow-popups'`
> o'rnatilgan. Uni o'chirmang.

---

## 1-qadam — Google Cloud loyihasini yaratish

1. https://console.cloud.google.com/ ga kiring.
2. Yuqoridagi loyiha ro'yxatidan **New Project** → nom bering (masalan `RegistonLife`) → **Create**.

## 2-qadam — OAuth consent screen (rozilik oynasi)

1. Chap menyudan **APIs & Services → OAuth consent screen**.
2. **User Type**: `External` → **Create**.
3. Majburiy maydonlarni to'ldiring:
   - App name: `RegistonLife`
   - User support email: o'z emailingiz
   - Developer contact: o'z emailingiz
4. **Save and Continue** (Scopes va Test users bosqichlarini standart qoldirsangiz bo'ladi).
5. Sinov bosqichida (`Testing`) faqat qo'shilgan test foydalanuvchilar kira oladi.
   Barcha uchun ochish uchun keyinroq **Publish App** qilasiz.

## 3-qadam — OAuth Client ID yaratish

1. **APIs & Services → Credentials → + Create Credentials → OAuth client ID**.
2. **Application type**: `Web application`.
3. **Authorized JavaScript origins** ga qo'shing (ilova ochiladigan manzillar):
   - `http://localhost:8000`
   - `http://127.0.0.1:8000`
   - Ishlab chiqarishda o'z domeningiz: `https://sizning-domeningiz.uz`
4. **Authorized redirect URIs** — iPhone'ga o'rnatilgan ilova (PWA) uchun **majburiy**.
   Quyidagilarni aynan shu ko'rinishda qo'shing:
   - `http://localhost:8000/api/auth/google/callback/login/`
   - `http://localhost:8000/api/auth/google/callback/register/`
   - `https://sizning-domeningiz.uz/api/auth/google/callback/login/`
   - `https://sizning-domeningiz.uz/api/auth/google/callback/register/`

   > Nega ikkita: "Kirish" va "Ro'yxatdan o'tish" alohida ishlashi kerak — rejim
   > manzilning o'zida beriladi, Google esa manzilni **aynan** mos kelishini talab qiladi.
   > Bu manzillar qo'shilmasa, iPhone ilovasida kirish `redirect_uri_mismatch` xatosi beradi.

5. **Create** → chiqqan **Client ID** (`....apps.googleusercontent.com`) ni nusxa oling.

## 4-qadam — `.env` fayliga yozish

Loyiha papkasida `.env.example` dan nusxa olib `.env` yarating va Client ID ni joylang:

```
GOOGLE_OAUTH_CLIENT_ID=8801234567-abcdefg.apps.googleusercontent.com
```

> Frontend ham, backend ham **aynan shu** Client ID dan foydalanadi (bittasi yetarli).

## 5-qadam — Serverni qayta ishga tushirish

```bash
python manage.py runserver
```

Endi login oynasida haqiqiy **"Google orqali kirish"** tugmasi chiqadi.

---

## Qanday ishlaydi (texnik)

Ikkita oqim bor — qurilmaga qarab avtomatik tanlanadi.

**A) Popup (odatiy: kompyuter, Android, brauzerdagi Safari)**
1. Foydalanuvchi Google tugmasini bosadi → Google `id_token` (JWT) qaytaradi.
2. Frontend uni `POST /api/auth/google/` ga yuboradi (`mode`: `login` yoki `register`).
3. Backend tokenni Google kutubxonasi bilan tekshiradi (audience = sizning Client ID).
4. Email bo'yicha foydalanuvchi topiladi (`login`) yoki yaratiladi (`register`),
   so'ng ilova o'zining JWT (access + refresh) tokenlarini qaytaradi.

**B) Redirect (iPhone'ga bosh ekranga o'rnatilgan ilova)**

iOS'da o'rnatilgan PWA ichida popup oynasi ochilganda `window.opener` bo'sh bo'ladi va
Google javobi ilovaga qaytmaydi — shuning uchun bu holatda redirect oqimi ishlatiladi:
1. Tugma bosilganda butun sahifa Google'ga o'tadi.
2. Google `/api/auth/google/callback/<login|register>/` manziliga form-POST qiladi.
3. Backend `g_csrf_token` (cookie + tana mosligi) va `credential` ni tekshiradi.
4. Kichik sahifa qaytariladi: u tokenlarni saqlab, rolga mos sahifaga yo'naltiradi.

Ikkala oqim ham bitta mantiqdan foydalanadi (`resolve_google_user`), shuning uchun
"Kirish / Ro'yxatdan o'tish" ajratilishi bir xil ishlaydi.

Yangi foydalanuvchida telefon raqam va shartlarga rozilik so'raladi (majburiy oyna).

## Rollarni belgilash

Google orqali kirgan har bir yangi foydalanuvchi **`user` (mijoz)** roli bilan yaratiladi.
Ishchi yoki admin qilish uchun **Django admin** (`/admin/`) → Users → kerakli foydalanuvchi →
**role** maydonini `worker` yoki `admin` ga o'zgartiring.

## Ishlab chiqarish (production) eslatmasi

- `.env` da `DJANGO_DEBUG=False` qiling.
- `DJANGO_ALLOWED_HOSTS` va `DJANGO_SECRET_KEY` ni ham to'g'ri sozlang.
- Google Cloud'da **Authorized JavaScript origins** ga production domeningizni qo'shing.
