"""Application constants"""

# Supported platforms
SUPPORTED_PLATFORMS = [
    "youtube", "youtu.be",
    "twitter", "x.com",
    "facebook", "fb.watch",
    "instagram",
    "tiktok",
    "vimeo",
    "dailymotion",
    "reddit",
    "twitch"
]

# File formats
VIDEO_FORMAT = "mp4"
AUDIO_FORMAT = "mp3"

# Quality presets
QUALITY_LABELS = {
    "2160": "4K (2160p)",
    "1440": "2K (1440p)",
    "1080": "Full HD (1080p)",
    "720": "HD (720p)",
    "480": "SD (480p)",
    "360": "Low (360p)",
    "240": "Very Low (240p)",
    "144": "Minimal (144p)"
}

# Callback data prefixes
CB_VIDEO = "video"
CB_AUDIO = "audio"
CB_QUALITY = "quality"
CB_CANCEL = "cancel"

# Messages
MSG_START = """🎬 مرحباً بك في بوت تحميل الفيديو والصوت!

📥 أرسل لي رابط فيديو من أي منصة وسأساعدك في تحميله.

✅ المنصات المدعومة:
YouTube, Twitter, Instagram, TikTok, Facebook, Vimeo وغيرها...

🚀 ابدأ بإرسال رابط الآن!"""

MSG_INVALID_LINK = "❌ الرابط غير صالح. الرجاء إرسال رابط صحيح."
MSG_UNSUPPORTED_PLATFORM = "❌ المنصة غير مدعومة حالياً."
MSG_EXTRACTING = "🔍 جاري استخراج بيانات الفيديو..."
MSG_DOWNLOADING = "📥 جاري التحميل..."
MSG_PROCESSING = "⚙️ جاري المعالجة..."
MSG_UPLOADING = "📤 جاري الرفع..."
MSG_ERROR = "❌ حدث خطأ. الرجاء المحاولة مرة أخرى."
MSG_PRIVATE_VIDEO = "🔒 هذا الفيديو خاص أو محذوف."
MSG_TIMEOUT = "⏱️ انتهت المهلة. الرجاء المحاولة مرة أخرى."
MSG_TOO_LARGE = "📦 الملف كبير جداً للرفع على Telegram."
MSG_CHOOSE_FORMAT = "📋 اختر نوع التحميل:"
MSG_CHOOSE_QUALITY = "🎬 اختر الجودة المطلوبة:"
MSG_SUCCESS = "✅ تم الإرسال بنجاح!"

# Rate limiting
RATE_LIMIT_MESSAGES = 20  # messages per minute
RATE_LIMIT_DOWNLOADS = 5   # downloads per hour per user
