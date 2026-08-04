# RegistonLife — PythonAnywhere (bepul tarif) ga joylashtirish

Bu qo'llanma loyihani PythonAnywhere'ning **Beginner (bepul)** tarifida ishga
tushirish uchun. Quyidagi barcha qadamlar bepul akkauntda bajariladi.

Hujjatda `<FOYDALANUVCHI>` deb yozilgan joyga o'z PythonAnywhere login'ingizni
qo'ying (masalan `millenium` bo'lsa, domen `millenium.pythonanywhere.com`).

---

## 0. Muhim: Python versiyasi

| | Versiya |
|---|---|
| Lokal kompyuteringiz | Python 3.13 |
| PythonAnywhere'da eng yangisi | **Python 3.12** (`innit` system image) |
| Django 6.0.7 talabi | Python **≥ 3.12** |

Ya'ni loyiha PythonAnywhere'da ishlaydi, lekin **Python 3.12 tanlanishi shart** —
3.10 yoki 3.11 da Django 6.0 umuman o'rnatilmaydi.

**Avval buni tekshiring:** yuqori o'ng burchakdagi **Account** → **System image**.
Agar `innit` bo'lmasa, `innit` ni tanlab saqlang (bu bepul akkauntda ham bor).

---

## 1. Kodni serverga yuklash

Bash konsolini oching: **Consoles** → **Bash**.

### Variant A — Git orqali (tavsiya etiladi)

Keyinchalik yangilanishlarni bir buyruq bilan tortib olasiz.

Lokal kompyuteringizda (loyiha hali git repozitoriysi emas):

```bash
git init && git add . && git commit -m "RegistonLife: dastlabki versiya"
```

Keyin GitHub'da bo'sh (private) repozitoriy ochib, uni yuklang. So'ng
PythonAnywhere Bash konsolida:

```bash
git clone https://github.com/<SIZNING-AKKAUNT>/<REPO>.git ~/Swimming_pool
```

> `.gitignore` allaqachon tayyorlangan: `.env`, `db.sqlite3`, `media/`,
> `staticfiles/` va `.venv/` git'ga tushmaydi.

### Variant B — ZIP fayl orqali

1. Lokalda loyihani ZIP qiling — lekin `.venv`, `staticfiles`, `__pycache__`
   papkalarini **qo'shmang** (ular serverda qayta yaratiladi va 512 MB joyni
   behuda egallaydi).
2. **Files** bo'limi → **Upload a file** orqali ZIP'ni yuklang.
3. Bash konsolida oching:

```bash
unzip ~/Swimming_pool.zip -d ~/Swimming_pool
```

---

## 2. Virtual muhit va kutubxonalar

Bash konsolida:

```bash
mkvirtualenv --python=/usr/bin/python3.12 registonlife
```

```bash
cd ~/Swimming_pool && pip install --no-cache-dir -r requirements.txt
```

> `--no-cache-dir` — bepul akkauntda atigi 512 MB joy bor, kesh saqlanmasin.
> O'rnatish 2–4 daqiqa davom etishi mumkin.

Bo'sh joyni tekshirish: `df -h ~` yoki **Files** sahifasidagi ko'rsatkich.

---

## 3. `.env` faylini yaratish

`.env.production.example` faylidagi namunadan foydalaning. Bash konsolida:

```bash
cd ~/Swimming_pool && cp .env.production.example .env && nano .env
```

Avval yangi `SECRET_KEY` yarating (namunada u ataylab bo'sh — bu fayl git'da
turadi, ichida haqiqiy kalit bo'lmasligi kerak):

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Chiqqan qatorni nusxalab, `.env` dagi `DJANGO_SECRET_KEY=` ga qo'ying.
Qolgan joylarda `<FOYDALANUVCHI>` larni almashtiring. Eng muhimlari:

```ini
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=<FOYDALANUVCHI>.pythonanywhere.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://<FOYDALANUVCHI>.pythonanywhere.com
DJANGO_SECRET_KEY=<yangi-maxfiy-kalit>
GOOGLE_OAUTH_CLIENT_ID=<google-client-id>
```

Nano'da saqlash: `Ctrl+O` → `Enter` → `Ctrl+X`.

> **Diqqat:** `DJANGO_DEBUG=False` bo'lishi shart. `True` qolsa, xatolik
> sahifasi maxfiy kalit va butun sozlamalarni har qanday tashrifchiga
> ko'rsatib qo'yadi.

---

## 4. Baza va statik fayllar

```bash
cd ~/Swimming_pool && python manage.py migrate && python manage.py collectstatic --noinput
```

Bu toza (bo'sh) baza yaratadi — sinov uchun eng to'g'ri yo'l.

> **Lokal bazangizdagi ma'lumotlar kerak bo'lsa:** `db.sqlite3` faylini
> **Files** → **Upload a file** orqali `~/Swimming_pool/` ichiga yuklang.
> Bunda `migrate` shart emas, lekin lokal test ma'lumotlari (`dev_admin`,
> `dev_worker` kabi) ham birga ko'chadi.

---

## 5. Web ilovani sozlash

**Web** tab → **Add a new web app**:

1. Domen: `<FOYDALANUVCHI>.pythonanywhere.com` → **Next**
2. **Manual configuration** ni tanlang (❗ "Django" ni **emas** — u yangi,
   bo'sh loyiha yaratadi)
3. **Python 3.12** ni tanlang

Keyin shu **Web** sahifasida quyidagilarni to'ldiring:

### 5.1. Virtualenv

**Virtualenv** bo'limiga yozing:

```
/home/<FOYDALANUVCHI>/.virtualenvs/registonlife
```

### 5.2. WSGI configuration file

**Code** bo'limidagi `/var/www/<FOYDALANUVCHI>_pythonanywhere_com_wsgi.py`
havolasini bosing. Ichidagi **hamma narsani o'chirib**, o'rniga loyihadagi
[`deploy/pythonanywhere_wsgi.py`](deploy/pythonanywhere_wsgi.py) mazmunini
nusxalang va `<FOYDALANUVCHI>` ni almashtiring. **Save**.

### 5.3. Statik fayllar (Static files)

Ikkita qator qo'shing:

| URL | Directory |
|---|---|
| `/static/` | `/home/<FOYDALANUVCHI>/Swimming_pool/staticfiles` |
| `/media/` | `/home/<FOYDALANUVCHI>/Swimming_pool/media` |

> `/static/` uchun bu qator majburiy emas (WhiteNoise ham berib turadi), lekin
> u bilan tezroq ishlaydi. **`/media/` qatori esa zarur** — to'lov cheklari
> rasmi shusiz ko'rinmaydi. Agar mapping qilishni istamasangiz, `.env` da
> `DJANGO_SERVE_MEDIA=True` qo'ying.

### 5.4. HTTPS

**Security** bo'limida **Force HTTPS** ni yoqing.

### 5.5. Ishga tushirish

Yuqoridagi katta yashil **Reload** tugmasini bosing.

---

## 6. Google Sign-In'ni yangi domenga ulash

Bu qadamsiz saytga kirish ishlamaydi — Google faqat ro'yxatdan o'tgan
domenlardan kelgan so'rovlarni qabul qiladi.

[Google Cloud Console](https://console.cloud.google.com/apis/credentials) →
loyihangiz → **OAuth 2.0 Client IDs** → Web client:

**Authorized JavaScript origins** ga qo'shing:

```
https://<FOYDALANUVCHI>.pythonanywhere.com
```

**Authorized redirect URIs** ga qo'shing (iOS'dagi PWA redirect oqimi uchun):

```
https://<FOYDALANUVCHI>.pythonanywhere.com/api/auth/google/callback/login/
https://<FOYDALANUVCHI>.pythonanywhere.com/api/auth/google/callback/register/
```

Eski `localhost` qatorlarini o'chirmang — lokal ishlash uchun kerak.

> O'zgarishlar Google tomonida bir necha daqiqada kuchga kiradi.

---

## 7. Adminni tayinlash

Tizimga kirish **faqat Google orqali**, shuning uchun admin yaratadigan forma
yo'q. Tartib shunday:

1. Saytga kiring: `https://<FOYDALANUVCHI>.pythonanywhere.com`
2. **Ro'yxatdan o'tish** → Google bilan kiring (roli `user` bo'ladi)
3. Bash konsolida rolni ko'taring:

```bash
cd ~/Swimming_pool && python manage.py promote_admin siz@gmail.com
```

Ishchi tayinlash:

```bash
cd ~/Swimming_pool && python manage.py promote_admin xodim@gmail.com --role worker
```

Ro'yxatni ko'rish:

```bash
cd ~/Swimming_pool && python manage.py promote_admin --list
```

> Rol o'zgargach, brauzerda tizimdan chiqib qayta kiring — yangi rol JWT
> token'ga faqat kirish paytida yoziladi.

---

## 8. Tekshirish ro'yxati

| Manzil | Kutilgan natija |
|---|---|
| `/` | Landing sahifa, jadval va narxlar ko'rinadi |
| `/static/img/logo-mark.png` | Logo ochiladi (statik fayllar ishlayapti) |
| Google bilan kirish | Modal ochiladi, kirish o'tadi |
| `/manage/` | Admin uchun panel (boshqalarga yopiq) |
| `/worker/dashboard/` | Ishchi paneli |
| `/admin/` | Django admin (admin roli + `is_staff`) |
| Chek yuklash → rasm ko'rinishi | `/media/` mapping to'g'ri |

Xatolik bo'lsa: **Web** tab → **Error log** (eng oxirgi qatorlar).
Loyihada logging konsolga yo'naltirilgan, shuning uchun to'liq traceback
o'sha yerda chiqadi.

---

## 9. Kodni yangilash (keyingi deploy)

```bash
cd ~/Swimming_pool && git pull && pip install --no-cache-dir -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput
```

So'ng **Web** tab → **Reload**. Reload'siz o'zgarishlar ko'rinmaydi.

---

## 10. Bepul tarifning cheklovlari

| Cheklov | Loyihaga ta'siri |
|---|---|
| 512 MB disk | Yetadi (kutubxonalar ~250 MB). Chek rasmlari ko'payib ketsa, eskilarini tozalab turing. |
| Faqat SQLite (MySQL/Postgres yo'q) | Loyiha allaqachon SQLite'da — muammo yo'q. Bir vaqtning o'zida ko'p yozuv bo'lsa "database is locked" chiqishi mumkin. |
| Bitta web ilova, faqat `*.pythonanywhere.com` | O'z domeningizni ulab bo'lmaydi. HTTPS bepul beriladi. |
| Tashqi internet — faqat "whitelist" | Google (`.google.com`, `.googleapis.com`) va `api.telegram.org` ro'yxatda bor → **Google kirish ham, Telegram bildirishnomalari ham ishlaydi**. |
| Kuniga 100 CPU soniya | Bu konsol va rejalashtirilgan vazifalarga tegishli; sayt tashrifchilarining so'rovlariga emas. |
| Ilova muddati | PythonAnywhere vaqti-vaqti bilan ilova hali kerakligini tasdiqlashni so'raydi — **Web** tab'dagi tugmani bosib uzaytirasiz, aks holda sayt to'xtaydi. |
| Har bir web ilova bir necha soatda qayta ishga tushadi | Xotiradagi holat saqlanmaydi — loyihada bunga bog'liq narsa yo'q. |

---

## 11. Tez-tez uchraydigan xatoliklar

**`DisallowedHost ... You may need to add '<domen>' to ALLOWED_HOSTS`**
→ `.env` dagi `DJANGO_ALLOWED_HOSTS` domen bilan mos emas. Tuzating va Reload.

**`CSRF verification failed. Origin checking failed`** (admin panelga kira olmaslik)
→ `.env` da `DJANGO_CSRF_TRUSTED_ORIGINS=https://<FOYDALANUVCHI>.pythonanywhere.com`
qo'shilmagan yoki `https://` yozilmagan.

**Logo/ikonkalar chiqmayapti**
→ `python manage.py collectstatic --noinput` bajarilmagan yoki Reload
bosilmagan.

**Chek rasmlari 404**
→ `/media/` mapping qo'shilmagan (5.3-bo'lim), yoki `DJANGO_SERVE_MEDIA=True`
qo'yilmagan.

**"Kirishda xatolik" / Google oynasi bo'sh**
→ Google Cloud Console'da yangi domen `Authorized JavaScript origins` ga
qo'shilmagan (6-bo'lim). Brauzer konsolidagi xatoni ham tekshiring.

**`ModuleNotFoundError: No module named 'core'`**
→ WSGI faylidagi `path` noto'g'ri yoki Web tab'dagi Virtualenv yo'li bo'sh.

**`ImportError` / `django` topilmadi**
→ Web tab → **Virtualenv** maydoni to'ldirilmagan
(`/home/<FOYDALANUVCHI>/.virtualenvs/registonlife`).
