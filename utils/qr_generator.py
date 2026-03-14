import io

import qrcode


def build_upi_url(amount, transaction_id, payee="merchant@bank", merchant_name="PineGuard Store"):
    return (
        f"upi://pay?pa={payee}&pn={merchant_name.replace(' ', '%20')}"
        f"&am={amount}&cu=INR&tn={transaction_id}"
    )


def generate_qr_code(amount, transaction_id):
    upi_url = build_upi_url(amount=amount, transaction_id=transaction_id)
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(upi_url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer, upi_url
