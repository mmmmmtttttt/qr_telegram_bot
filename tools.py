import io
import qrcode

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
    
    img = qr.make_image(fill_color = fill_color, back_color = back_color)
    buffer = io.BytesIO()
    img.save(buffer, format = "PNG")
    return buffer.getvalue()

