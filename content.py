"""Rotating daily newsletter content: one useful tip + one Epic Code Tech promo.

Edit these lists freely; the bot picks one item per day by day-of-year,
so no daily manual work is needed. Keep the promo to ONE line per message
so subscribers stay instead of blocking the bot.
"""

TIPS = [
    "💡 نصيحة اليوم: حط QR الواي فاي على طاولة الكافيه، الزبون يتصل بمسحة واحدة بدون ما يسأل عن كلمة السر.",
    "💡 نصيحة اليوم: QR رابط الواتساب برسالة جاهزة يخلي الزبون يطلب بضغطة، بدل ما يكتب الرقم بنفسه.",
    "💡 نصيحة اليوم: جرّب مسح أي QR قبل طباعته، وتأكد إن اللون غامق كفاية عشان الكاميرا تقراه بسرعة.",
    "💡 نصيحة اليوم: بطاقة اتصال vCard كـ QR على بطاقتك المطبوعة تحفظ رقمك في جوال العميل بمسحة واحدة.",
    "💡 نصيحة اليوم: لو عندك أكثر من فرع، QR منيو واحد برابط محدّث يوفر عليك إعادة الطباعة كل ما تغيّر الأسعار.",
    "💡 نصيحة اليوم: تابع أي QR يجيب أكثر مسحات، وده بيوريك أي قناة تسويق شغالة فعلاً.",
    "💡 نصيحة اليوم: لوحة مؤشرات بسيطة من ملف Excel توريك مبيعات كل فرع يوم بيوم بدون حسابات يدوية.",
]

PROMOS = [
    "📊 من Epic Code Tech: لوحات Power BI وExcel لمبيعات الفروع والإشغال، تبدأ من 500 ريال مع نموذج مجاني صغير. للطلب: https://wa.me/966558971433",
    "🤖 من Epic Code Tech: بوتات تيليجرام للتقارير اليومية والتنبيهات التلقائية لإدارتك. للطلب: https://wa.me/966558971433",
    "⚙️ من Epic Code Tech: أتمتة تقارير بايثون وExcel توفر ساعات شغل يدوي كل أسبوع. للطلب: https://wa.me/966558971433",
    "🌐 تعرف على خدمات Epic Code Tech وأعمالها: https://mmmmmtttttt.github.io/epic-code-tech/",
    "📱 جرّب تطبيق TechUtils لأدوات الشبكة وسرعة الإنترنت: https://play.google.com/store/apps/details?id=com.Medo.techUtils",
    "🧹 من Epic Code Tech: تنظيف بيانات واستخراج بيانات ويب وتحويلها لتقارير جاهزة. للطلب: https://wa.me/966558971433",
    "📈 عندك بيانات مبيعات أو حجوزات وما عارف تستفيد منها؟ أبدأ ليك بنموذج لوحة مجاني صغير من بياناتك: https://wa.me/966558971433",
]

SERVICES_TEXT = (
    "خدمات Epic Code Tech:\n"
    "📊 لوحات Power BI وExcel — من 500 ريال\n"
    "⚙️ أتمتة بايثون وتقارير — من 600 ريال\n"
    "🤖 بوتات تيليجرام — من 500 ريال\n"
    "🧹 استخراج وتنظيف بيانات — من 400 ريال\n"
    "📈 تحليل Excel متقدم — من 300 ريال\n\n"
    "الموقع: https://mmmmmtttttt.github.io/epic-code-tech/\n"
    "واتساب: https://wa.me/966558971433"
)


def daily_message(day_of_year: int) -> str:
    tip = TIPS[day_of_year % len(TIPS)]
    promo = PROMOS[day_of_year % len(PROMOS)]
    return f"{tip}\n\n{promo}\n\nلإلغاء النشرة: /unsubscribe"


def caption_footer(qr_count: int) -> str:
    """One short rotating promo line under each generated QR."""
    lines = [
        "من Epic Code Tech — لوحات بيانات وبوتات: https://mmmmmtttttt.github.io/epic-code-tech/",
        "عجبك البوت؟ شاركه مع صاحب محل يحتاجه 🙏",
        "اشترك في النشرة اليومية بزر «النشرة» في /start",
    ]
    return lines[qr_count % len(lines)]
