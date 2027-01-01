import io
import qrcode
from PIL import Image

QR_COLORS: dict[str, tuple[str, str]] = {
        "black": ("black", "white"),
        "blue": ("#0f4c81", "white"),
        "red": ("#b91c1c", "white"),
        "green": ("#15803d", "white"),
}

QR_COLOR_LABELS: dict[str, str] = {
        "black" : "أسود",
        "blue" : "أزرق",
        "red" : "أحمر",
        "green" : "أخضر",
}

QR_SIZES: dict[str, int] = {
        "s" : 6,
        "m" : 10,
        "l" : 16,
}

QR_SIZE_LABELS: dict[str, str] = {
        "s" : "صغير",
        "m" : "متوسط",
        "l" : "كبير",
}

def generate_qr_bytes(
         text: str,
         color_key: str = "black",
         back_color: str = "white",
         size_key: str = "m",
         border: int = 4) -> bytes:

    """ توليد صور QR بصيغة PNG و إرجاعها ك bytes."""
    
    cleaned = (text or "").strip()
    
    if not cleaned:
        raise ValueError("النص فارغ")

    fill_color, back_color = QR_COLORS.get(color_key, QR_COLORS["black"])
    box_size = QR_SIZES.get(size_key, QR_SIZES["m"])
    
    qr = qrcode.QRCode(
            version = None,
            error_correction = qrcode.constants.ERROR_CORRECT_M,
            box_size = box_size,
            border = border,
            )
            
    qr.add_data(cleaned)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color = fill_color, back_color = back_color).convert("RGB")
    # Telegram scales every photo to the same display width, so pixel size
    # alone looks identical. Put the QR on a fixed canvas so the chosen
    # size is visible in chat: small/medium/large occupy 45/70/95%.
    canvas_size = 1000
    ratio = {"s": 0.45, "m": 0.70, "l": 0.95}.get(size_key, 0.70)
    target = int(canvas_size * ratio)
    img = img.resize((target, target), Image.NEAREST)
    canvas = Image.new("RGB", (canvas_size, canvas_size), back_color)
    offset = (canvas_size - target) // 2
    canvas.paste(img, (offset, offset))
    img = canvas
    buffer = io.BytesIO()
    img.save(buffer, format = "PNG")
    return buffer.getvalue()

