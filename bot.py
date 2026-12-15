import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from aiogram import web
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
    size_name = QR_COLOR_LABELS.get(size_key, "m")
    return f"تم إنشاء رمز QR بنجاح..\n اللون: {color_name} | الحجم: {size_name}."

@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
            "طريقة استخدام البوت:\n"
        "1. أرسل أي نص أو رابط مباشرة، أو استخدم الأمر /qrcode لبدء إنشاء باركود.\n"
        "2. انتظر لحظات أثناء فحص النص وتجهيز الباركود.\n"
        "3. بعد ظهور الباركود، يمكنك تغيير لونه أو حجمه من الأزرار أسفله.\n"
        "4. إذا واجهتك مشكلة، اضغط على زر «الإبلاغ عن مشكلة»."
    )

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
    
    status_msg = await message.answer(
            "جاري التحقق من النص 🔍", reply_markup = build_report_keyboard(),
    )
    await asyncio.sleep(1.5)
    await status_msg.edit_text(
            "جار تجهيز الباركود ⚙️", reply_markup = build_report_keyboard(),
        )

    try:
        qr_bytes = await asyncio.to_thread (
            generate_qr_bytes, text,
            state["text"],
            state["color"],
            state["size"],
            )
        
    except ValueError:
        await message.answer("تعذر إنشاء الرمز، تأكد من ارسال نص غير فارغ.")
        return

    assert isinstance(qr_bytes, (bytes, bytearray))
    photo = BufferedInputFile(qr_bytes, filename = "qr_code.png")
    keyboard = build_qr_keyboard(state["color"], state["size"])
    caption = build_caption(state["color"], state["size"])
    
    await asyncio.sleep(5)
    
    await message.answer_photo(
            photo = photo,
            caption = caption,
            reply_markup = keyboard,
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
    await start_http_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    print("Bot is starting...")
    asyncio.run(main())