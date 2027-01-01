import asyncio
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import quote
from pathlib import Path
from dotenv import load_dotenv
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart, Command
from aiogram.types import (
        BufferedInputFile,
        CallbackQuery,
        InlineKeyboardButton,
        InlineKeyboardMarkup,
        InputMediaPhoto,
        Message,
        )

import db
from content import SERVICES_BUTTONS, SERVICES_TEXT, caption_footer, daily_message
from tools import (
        QR_COLOR_LABELS,
        QR_SIZE_LABELS,
        generate_qr_bytes,
        )

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
admin_raw = os.getenv("ADMIN_ID", "").strip()
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN غير موجود في ملف .env")
if not admin_raw.isdigit():
    raise ValueError("ADMIN_ID يجب ان يكون رقما صحيحا في ملف .env")
ADMIN_ID = int(admin_raw)
    
dp = Dispatcher()

# تخزين مؤقت لأخر نص أرسله كل مستخدم و حالته الحالية (اللون، الحجم)
user_states: dict[int, dict[str, str]] = {}

class ReportState(StatesGroup):
    waiting_for_description = State()
    
async def health_handler(request):
    return web.Response(text="OK")

async def start_http_server():
    port = int(os.getenv("PORT", "8080"))
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

def build_report_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
            inline_keyboard = [
                [InlineKeyboardButton(text = "إبلاغ عن مشكلة ⚠️", callback_data = "qr:report")]
                ]
    )

def build_qr_keyboard(color_key: str, size_key: str) -> InlineKeyboardMarkup:
    """ بناء لوحة أزرار تغيير اللون والحجم مع تمييز الخيار النشط."""
    color_row = [
            InlineKeyboardButton(
                    text = f"{'✅ ' if k == color_key else ' '}{label}",
                    callback_data = f"qr:color:{k}",
            )
            for k, label in QR_COLOR_LABELS.items()
    ]
    
    size_row = [
            InlineKeyboardButton (
                    text = f"{'✅ ' if k == size_key else ' '}{label}",
                    callback_data = f"qr:size:{k}",
            )
            for k, label in QR_SIZE_LABELS.items()
    ]
    
    report_row = [
        InlineKeyboardButton(text="⚠️ الإبلاغ عن مشكلة", callback_data="qr:report")
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=[color_row, size_row, report_row])
    
def build_caption(color_key: str, size_key: str) -> str:
    color_name = QR_COLOR_LABELS.get(color_key, "أسود")
    size_name = QR_SIZE_LABELS.get(size_key, "متوسط")
    return f"تم إنشاء رمز QR بنجاح..\n اللون: {color_name} | الحجم: {size_name}."

def build_start_keyboard(user_id: int) -> InlineKeyboardMarkup:
    subscribed = db.is_subscribed(user_id)
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔳 إنشاء QR", callback_data="menu:qr"),
         InlineKeyboardButton(text="🧰 أدوات الأعمال", callback_data="menu:tools")],
        [InlineKeyboardButton(text="📊 خدمات Epic Code Tech", callback_data="menu:services")],
        [InlineKeyboardButton(
            text="🔕 إلغاء النشرة اليومية" if subscribed else "📰 اشترك في النشرة اليومية",
            callback_data="menu:newsletter")],
        [InlineKeyboardButton(text="📤 شارك البوت", switch_inline_query="جرّب بوت إنشاء QR مجاناً")],
    ])

def build_qr_type_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 نص أو رابط", callback_data="type:text"),
         InlineKeyboardButton(text="📶 شبكة واي فاي", callback_data="type:wifi")],
        [InlineKeyboardButton(text="👤 بطاقة اتصال", callback_data="type:vcard"),
         InlineKeyboardButton(text="💬 رابط واتساب", callback_data="type:whatsapp")],
        [InlineKeyboardButton(text="↩️ القائمة الرئيسية", callback_data="menu:home")],
    ])

def build_services_keyboard() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=label, url=url)] for label, url in SERVICES_BUTTONS]
    rows.append([InlineKeyboardButton(text="↩️ القائمة الرئيسية", callback_data="menu:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = message.from_user
    if user:
        db.register_user(user.id, user.username)
    await message.answer(
            "أهلاً بيك في بوت QR من Epic Code Tech 👋\n"
            "أرسل أي نص أو رابط وحأحوّله فوراً لرمز QR تقدر تغيّر لونه وحجمه بالأزرار.\n"
            "أو اختر من القائمة:",
            reply_markup=build_start_keyboard(user.id if user else message.chat.id),
    )

@dp.callback_query(F.data.startswith("menu:"))
async def handle_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if not callback.message:
        return
    action = (callback.data or "").split(":", 1)[1]
    user_id = callback.from_user.id
    db.register_user(user_id, callback.from_user.username)
    if action == "home":
        await callback.message.answer("اختر من القائمة:", reply_markup=build_start_keyboard(user_id))
    elif action == "qr":
        await callback.message.answer("اختر نوع الباركود العايز تنشئه 👇", reply_markup=build_qr_type_keyboard())
    elif action == "tools":
        await callback.message.answer(
            "أدوات الأعمال:\n"
            "/wifi — QR واي فاي للمحل أو الكافيه\n"
            "/vcard — بطاقة اتصال QR\n"
            "/whatsapp — QR رابط واتساب برسالة جاهزة")
    elif action == "services":
        await callback.message.answer(SERVICES_TEXT, reply_markup=build_services_keyboard())
    elif action == "newsletter":
        new_value = not db.is_subscribed(user_id)
        db.set_newsletter(user_id, new_value)
        await callback.message.answer(
            "تم الاشتراك في النشرة اليومية ✅ تصلك 9 صباحاً بتوقيت السعودية، وإلغاؤها أي وقت بـ /unsubscribe"
            if new_value else "تم إلغاء اشتراكك في النشرة. تقدر ترجع أي وقت من /start")

@dp.callback_query(F.data.startswith("type:"))
async def handle_qr_type(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if not callback.message:
        return
    tool = (callback.data or "").split(":", 1)[1]
    if tool == "text":
        await state.clear()
        await callback.message.answer("أرسل النص أو الرابط الآن 👇")
    elif tool in ("wifi", "vcard", "whatsapp"):
        prompts = {
            "wifi": "أرسل اسم الشبكة وكلمة السر بهذا الشكل:\nاسم الشبكة;كلمة السر",
            "vcard": "أرسل الاسم ورقم الجوال بهذا الشكل:\nالاسم;+9665xxxxxxxx",
            "whatsapp": "أرسل رقم الواتساب والرسالة الجاهزة بهذا الشكل:\n9665xxxxxxxx;مرحباً، عايز أطلب",
        }
        await state.set_state(ToolState.waiting_input)
        await state.update_data(tool=tool)
        await callback.message.answer(prompts[tool])

@dp.message(Command("subscribe"))
async def cmd_subscribe(message: Message) -> None:
    if message.from_user:
        db.register_user(message.from_user.id, message.from_user.username)
        db.set_newsletter(message.from_user.id, True)
    await message.answer("تم الاشتراك في النشرة اليومية ✅ تصلك 9 صباحاً بتوقيت السعودية.")

@dp.message(Command("unsubscribe"))
async def cmd_unsubscribe(message: Message) -> None:
    if message.from_user:
        db.set_newsletter(message.from_user.id, False)
    await message.answer("تم إلغاء اشتراكك في النشرة.")

@dp.message(Command("services"))
async def cmd_services(message: Message) -> None:
    await message.answer(SERVICES_TEXT, reply_markup=build_services_keyboard())

class ToolState(StatesGroup):
    waiting_input = State()

@dp.message(Command("wifi", "vcard", "whatsapp"))
async def cmd_tool(message: Message, state: FSMContext) -> None:
    tool = (message.text or "").split()[0].lstrip("/").split("@")[0]
    prompts = {
        "wifi": "أرسل اسم الشبكة وكلمة السر بهذا الشكل:\nاسم الشبكة;كلمة السر",
        "vcard": "أرسل الاسم ورقم الجوال بهذا الشكل:\nالاسم;+9665xxxxxxxx",
        "whatsapp": "أرسل رقم الواتساب والرسالة الجاهزة بهذا الشكل:\n9665xxxxxxxx;مرحباً، عايز أطلب",
    }
    await state.set_state(ToolState.waiting_input)
    await state.update_data(tool=tool)
    await message.answer(prompts[tool])

@dp.message(ToolState.waiting_input, F.text)
async def receive_tool_input(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    tool = data.get("tool", "")
    parts = [p.strip() for p in (message.text or "").split(";", 1)]
    await state.clear()
    if len(parts) != 2 or not all(parts):
        await message.answer("الصيغة غير صحيحة، جرّب الأمر من جديد وافصل بين الجزأين بـ ;")
        return
    if tool == "wifi":
        payload = f"WIFI:T:WPA;S:{parts[0]};P:{parts[1]};;"
    elif tool == "vcard":
        payload = f"BEGIN:VCARD\nVERSION:3.0\nFN:{parts[0]}\nTEL:{parts[1]}\nEND:VCARD"
    else:
        number = "".join(ch for ch in parts[0] if ch.isdigit())
        payload = f"https://wa.me/{number}?text={quote(parts[1])}"
    await send_qr(message, payload)

@dp.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not message.from_user or message.from_user.id != ADMIN_ID:
        return
    st = db.stats()
    await message.answer(
        f"👥 المستخدمون: {st['users']}\n📰 مشتركو النشرة: {st['subscribers']}\n🔳 رموز QR المنشأة: {st['qr_total']}")

@dp.message(Command("broadcast"))
async def cmd_broadcast(message: Message) -> None:
    """Admin only: /broadcast <text> sends to newsletter subscribers."""
    if not message.from_user or message.from_user.id != ADMIN_ID:
        return
    text = (message.text or "").partition(" ")[2].strip()
    if not text:
        await message.answer("الاستخدام: /broadcast نص الرسالة")
        return
    sent = await send_to_subscribers(message.bot, text)
    await message.answer(f"تم الإرسال إلى {sent} مشترك.")

async def send_to_subscribers(bot: Bot, text: str) -> int:
    sent = 0
    for user_id in db.subscribers():
        try:
            await bot.send_message(user_id, text)
            sent += 1
        except Exception:
            db.mark_blocked(user_id)
        await asyncio.sleep(0.05)  # stay under Telegram rate limits
    return sent

async def newsletter_scheduler(bot: Bot) -> None:
    """Send the daily newsletter at 09:00 Asia/Riyadh to opt-in subscribers."""
    tz = ZoneInfo("Asia/Riyadh")
    while True:
        now = datetime.now(tz)
        today = now.strftime("%Y-%m-%d")
        if now.hour == 9 and db.get_meta("last_newsletter") != today:
            db.set_meta("last_newsletter", today)
            await send_to_subscribers(bot, daily_message(now.timetuple().tm_yday))
        await asyncio.sleep(60)


@dp.message(Command("qrcode"))
async def cmd_qrcode(message: Message) -> None:
    await message.answer(
            "أهلاً بك! أرسل أي نص أو رابط وسأحوّله فوراً إلى رمز QR، ويمكنك بعدها تغيير لونه أو حجمه بالأزرار."
    )

@dp.callback_query(F.data == "qr:report")
async def handle_report_issue(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(ReportState.waiting_for_description)
    if callback.message:
        await callback.message.answer(
                "يرجى وصف المشكلة في رسالة واحدة، وسأقوم بإرسالها إلى المطور."
        )

@dp.message(ReportState.waiting_for_description, F.text)
async def receive_report_description(message: Message, state: FSMContext) -> None:
    description = (message.text or "").strip()
    if not description:
        await message.answer(
                "من فضلك اكتب وصف المشكلة في رسالة نصية واحدة."
        )
        return
        
    user = message.from_user
    user_id = message.from_user.id
    user_info = f"{user_id}"
    if user and user.username:
        user_info += f" (@{user.username})"
        
    try:
        await message.bot.send_message(
                ADMIN_ID,
                f"⚠️ بلاغ مشكلة جديدة\n"
                f"المستخدم: {user_info}\n"
                f"الوصف: {description}"
        )
        await message.answer("تم إرسال بلاغك إلى المطور بنجاح، شكراً لمساعدتنا.")
    except Exception:
        await message.answer("تعذر إرسال البلاغ حالياً، يرجى المحاولة لاحقاً.")
    finally:
        await state.clear()

@dp.message(F.text)
async def handle_qr_text(message: Message) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("من فضلك أرسل نصا او رابطا صالحا.")
        return
    
    if len(text) > 1000:
        await message.answer("النص طويل جدا، الرجاء ارسال نص أقل من 1000 حرف.")
        return

    user_id = message.from_user.id if message.from_user else message.chat.id
    state = user_states.setdefault(user_id, {"text": text, "color": "black", "size": "m"})
    state["text"] = text
    
    await send_qr(message, text)

async def send_qr(message: Message, text: str) -> None:
    user_id = message.from_user.id if message.from_user else message.chat.id
    if message.from_user:
        db.register_user(user_id, message.from_user.username)
    state = user_states.setdefault(user_id, {"text": text, "color": "black", "size": "m"})
    state["text"] = text
    # Mohammed's designed flow: status message -> edit in place -> delete -> QR photo.
    status_msg = await message.answer(
        "جاري التحقق من النص 🔍", reply_markup=build_report_keyboard())
    await asyncio.sleep(0.7)
    try:
        await status_msg.edit_text(
            "جاري إنشاء الباركود ⚙️", reply_markup=build_report_keyboard())
    except Exception:
        pass
    try:
        qr_bytes = await asyncio.to_thread(
            generate_qr_bytes, text, state["color"], "white", state["size"])
    except ValueError:
        await status_msg.edit_text("تعذر إنشاء الرمز، تأكد من ارسال نص غير فارغ.")
        return
    await asyncio.sleep(0.7)
    count = db.increment_qr(user_id)
    caption = build_caption(state["color"], state["size"]) + "\n" + caption_footer(count)
    await message.answer_photo(
        photo=BufferedInputFile(qr_bytes, filename="qr_code.png"),
        caption=caption,
        reply_markup=build_qr_keyboard(state["color"], state["size"]),
    )
    try:
        await status_msg.delete()
    except Exception:
        pass

@dp.callback_query(F.data.startswith("qr:"))
async def handle_qr_callback(callback: CallbackQuery) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return

    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer()
        return

    _, action, value = parts
    user_id = callback.from_user.id
    state = user_states.get(user_id)

    if not state or not state.get("text"):
        await callback.answer("أرسل نصا جديدا أولا لإنشاء رمز QR.", show_alert = True)
        return

    if action == "color" and value in QR_COLOR_LABELS:
        state["color"] = value
    elif action == "size" and value in QR_SIZE_LABELS:
        state["size"] = value
    else:
        await callback.answer("خيار غير معروف.")

    try:
        qr_bytes = await asyncio.to_thread(
                generate_qr_bytes,
                state["text"],
                state["color"],
                state["size"],
        )

    except ValueError:
        await callback.answer("تعذر تحديث الرمز.", show_alert = True)
        return

    media = InputMediaPhoto(
            media = BufferedInputFile(qr_bytes, filename = "qr_code.png"),
            caption = build_caption(state["color"], state["size"]),
    )

    keyboard = build_qr_keyboard(state["color"], state["size"])

    try:
        await callback.message.edit_media(media=media, reply_markup=keyboard)
    except Exception:
        pass

    await callback.answer("تم التحديث")

async def main() -> None:
    bot = Bot(token = BOT_TOKEN)
    db.init_db()
    asyncio.create_task(newsletter_scheduler(bot))
    await start_http_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    print("Bot is starting...")
    asyncio.run(main())