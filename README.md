# QR Code Generator Telegram Bot | بوت تيليجرام لتوليد رموز QR

بوت تيليجرام مبني بلغة بايثون ومكتبة `aiogram` لتوليد رموز QR مخصصة من النصوص والروابط بسرعة وسهولة، مع إمكانية تغيير اللون والحجم مباشرة عبر الأزرار التفاعلية، ونظام للإبلاغ عن المشكلات.

A Python-based Telegram bot built with `aiogram` that generates customizable QR codes from text and URLs, featuring interactive color and size customization buttons along with an issue-reporting system.

## المميزات | Features

* **توليد فوري لرموز QR:** تحويل أي نص أو رابط إلى رمز QR بمجرد إرساله أو عبر الأمر `/qrcode`.
* **تخصيص تفاعلي:** تغيير لون وحجم رمز QR مباشرة من خلال أزرار `Inline Keyboard` دون إعادة إرسال النص.
* **مراحل انتظار بصرية:** تحديث حالة المعالجة للمستخدم أثناء فحص النص وتجهيز الرمز.
* **نظام الإبلاغ عن المشكلات:** استقبال وصف المشكلة من المستخدم في رسالة واحدة وإرسالها مباشرة إلى المطور (`ADMIN_ID`).
* **هيكلة نظيفة وآمنة:** فصل منطق التوليد (`tools.py`) عن معالجات البوت (`bot.py`)، وحماية البيانات الحساسة عبر ملف `.env`.

* **Instant QR Generation:** Convert any text or URL into a QR code directly or via `/qrcode`.
* **Interactive Customization:** Change QR code colors and sizes seamlessly using inline buttons without resending the text.
* **Visual Processing Feedback:** Step-by-step status updates while validating input and generating the QR code.
* **Issue Reporting System:** Allows users to describe issues in a single message and forwards them directly to the developer (`ADMIN_ID`).
* **Clean & Secure Architecture:** Separates QR generation logic (`tools.py`) from bot handlers (`bot.py`) and secures credentials using `.env`.

## هيكل المشروع | Project Structure

├── bot.py          # معالجات الأوامر والأزرار وإدارة الحالات | Bot handlers, commands, and FSM states
├── tools.py        # دوال توليد وتخصيص رموز QR | QR code generation and customization utilities
├── .env            # المتغيرات الحساسة (غير مرفوع على GitHub) | Environment variables (ignored by Git)
├── .gitignore      # استبعاد الملفات الحساسة والمؤقتة | Git ignore rules
└── README.md       # توثيق المشروع | Project documentation

## المتطلبات والتشغيل | Installation & Setup

### 1. تثبيت المكتبات المطلوبة | Install Dependencies

pip install aiogram "qrcode[pil]" Pillow python-dotenv

### 2. إعداد ملف البيئة `.env` | Configure `.env`

أنشئ ملفاً باسم `.env` في نفس مجلد المشروع وأضف فيه القيم التالية:
Create a `.env` file in the project root directory and add:

BOT_TOKEN=your_telegram_bot_token_here
ADMIN_ID=your_telegram_numeric_id_here

### 3. تشغيل البوت | Run the Bot

python bot.py

## الأوامر المتاحة | Available Commands

* `/start` — عرض طريقة استخدام البوت | Show bot usage instructions.
* `/qrcode` — بدء إنشاء رمز QR جديد | Start generating a new QR code.

## التوسيع 2027-01-01 | Expansion
- قاعدة بيانات SQLite (`db.py`): تسجيل المستخدمين، اشتراك النشرة، إحصائيات.
- نشرة يومية اختيارية 9 صباحاً بتوقيت السعودية (`content.py`): نصيحة + إعلان واحد لخدمات Epic Code Tech بالتناوب، إلغاء بـ `/unsubscribe`.
- أدوات أعمال: `/wifi` و`/vcard` و`/whatsapp`، و`/services` لعرض الخدمات، وزر مشاركة البوت.
- للإدارة: `/stats` و`/broadcast نص` (للمشتركين فقط).
- إصلاحات: تمرير اللون/الحجم الصحيح لتوليد QR، إزالة تأخير مصطنع 6.5 ثانية، تصحيح `requirements.txt`.
