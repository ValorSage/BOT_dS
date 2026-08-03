# 🚀 دليل الاستخدام السريع

## الخطوات الأساسية

### 1️⃣ الحصول على Bot Token

1. افتح Telegram
2. ابحث عن `@BotFather`
3. أرسل الأمر: `/newbot`
4. اتبع التعليمات واختر اسم للبوت
5. ستحصل على Token مثل:
   ```
   1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
   ```

### 2️⃣ إعداد البوت

**الطريقة السريعة:**
```bash
cd /app/telegram_bot
python3 setup.py
# ثم أدخل Token عندما يُطلب منك
```

**أو يدوياً:**
```bash
cd /app/telegram_bot
nano .env
# أضف Token في السطر الأول:
# BOT_TOKEN=your_token_here
```

### 3️⃣ تشغيل البوت

```bash
cd /app/telegram_bot
python3 main.py
```

أو:

```bash
cd /app/telegram_bot
bash run.sh
```

### 4️⃣ استخدام البوت

1. ابحث عن البوت الخاص بك في Telegram
2. أرسل `/start`
3. أرسل رابط فيديو من أي منصة
4. اختر:
   - 🎬 تحميل فيديو → اختر الجودة
   - 🎵 تحميل صوت → يتم التحميل مباشرة

---

## 🧪 اختبار الإعداد

قبل تشغيل البوت، يمكنك اختبار الإعداد:

```bash
cd /app/telegram_bot
python3 test_setup.py
```

سيفحص هذا:
- ✅ Bot Token
- ✅ FFmpeg
- ✅ قاعدة البيانات
- ✅ المكتبات

---

## 📁 هيكل المشروع

```
telegram_bot/
├── main.py              # ملف التشغيل الرئيسي
├── setup.py             # سكريبت الإعداد السريع
├── test_setup.py        # اختبار الإعداد
├── run.sh               # سكريبت تشغيل سريع
├── .env                 # إعدادات البوت (أضف Token هنا)
├── requirements.txt     # المكتبات المطلوبة
└── README.md            # الدليل الكامل
```

---

## ⚙️ الإعدادات المتقدمة

يمكنك تعديل `.env` لتخصيص البوت:

```env
# حجم الملف الأقصى (MB)
MAX_FILE_SIZE_MB=2000

# عدد التحميلات المتزامنة
MAX_CONCURRENT_DOWNLOADS=3

# مهلة التحميل (ثواني)
DOWNLOAD_TIMEOUT_SECONDS=600

# فاصل التنظيف التلقائي (دقائق)
CLEANUP_INTERVAL_MINUTES=30
```

---

## 🆘 حل المشاكل الشائعة

### البوت لا يستجيب
```bash
# تحقق من Token
grep BOT_TOKEN /app/telegram_bot/.env

# تحقق من السجلات
tail -f /app/telegram_bot/logs/bot.log
```

### فشل التحميل
```bash
# تحقق من FFmpeg
ffmpeg -version

# إذا لم يكن مثبتاً:
sudo apt-get install ffmpeg
```

### خطأ في الاتصال بالإنترنت
```bash
# اختبر الاتصال
ping -c 3 api.telegram.org
```

---

## 🎯 أمثلة روابط للاختبار

جرب هذه الروابط:

**YouTube:**
```
https://www.youtube.com/watch?v=dQw4w9WgXcQ
```

**Twitter:**
```
https://twitter.com/user/status/123456789
```

---

## 📝 ملاحظات مهمة

1. ⚠️ احتفظ بـ Token سرياً
2. ⚠️ لا تشارك `.env` مع أحد
3. ✅ يتم حذف الملفات المؤقتة تلقائياً
4. ✅ جميع التحميلات مسجلة في قاعدة البيانات
5. ⚠️ احترم حقوق الملكية عند التحميل

---

## 🛠️ أوامر مفيدة

```bash
# تشغيل البوت
python3 main.py

# اختبار الإعداد
python3 test_setup.py

# إعداد سريع
python3 setup.py

# عرض السجلات
tail -f logs/bot.log

# مسح الملفات المؤقتة
rm -rf temp/*

# إعادة تشغيل البوت
pkill -f "python3 main.py"
python3 main.py
```

---

## 📞 الدعم

إذا واجهت أي مشاكل:
1. راجع السجلات في `logs/bot.log`
2. تأكد من تثبيت جميع المتطلبات
3. تحقق من Bot Token صحيح

---

**مبروك! 🎉 البوت جاهز للاستخدام**
