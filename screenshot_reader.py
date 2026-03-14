from PIL import Image


MOCK_PAYMENT_DETAILS = {
    "utr": "60685736512",
    "amount": "2000",
    "date": "27 Feb 2026, 8:51 AM",
    "raw_text": (
        "UTR Number - 60685736512\n"
        "Payment Timestamp - 27 Feb 2026, 8:51 AM\n"
        "Amount - 2000"
    ),
}


def _ensure_image(image):
    if isinstance(image, Image.Image):
        return image
    if hasattr(image, "read"):
        image.seek(0)
        return Image.open(image)
    if isinstance(image, bytes):
        return Image.open(__import__("io").BytesIO(image))
    raise TypeError("Unsupported image type for receipt processing.")


def extract_payment_details(image):
    _ensure_image(image)
    return dict(MOCK_PAYMENT_DETAILS)


def parse_payment_evidence(image_bytes):
    details = extract_payment_details(image_bytes)
    return {
        "ocr_status": "success",
        "raw_text": details["raw_text"],
        "utr_number": details["utr"],
        "amount": details["amount"],
        "timestamp": details["date"],
    }
