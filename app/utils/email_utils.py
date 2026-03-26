import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 465))


def send_otp_email(to_email: str, otp: str):
    subject = "OTP Verification Code"

    html_template = f"""
    <html>
    <body style="font-family:Arial;background:#f4f6f8;padding:20px;">
        <div style="
            max-width:500px;
            margin:auto;
            background:white;
            padding:25px;
            border-radius:12px;
            box-shadow:0 4px 10px rgba(0,0,0,0.1);
            text-align:center;
        ">
            <h2 style="color:#333;">OTP Verification</h2>

            <p style="font-size:16px;color:#555;">
                Use the OTP below to verify your account:
            </p>

            <h1 style="
                color:#007bff;
                letter-spacing:6px;
                font-size:36px;
                margin:20px 0;
            ">
                {otp}
            </h1>

            <p style="color:#777;">
                This OTP is valid for a short time.
            </p>

            <hr style="margin:20px 0;">

            <p style="font-size:12px;color:#999;">
                If you didn’t request this, please ignore this email.
            </p>
        </div>
    </body>
    </html>
    """

    msg = MIMEMultipart()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_template, "html"))

    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)
        print("OTP email sent successfully")
    except Exception as e:
        print("Email sending failed:", e)


def _send_email(to_email: str, subject: str, body: str, is_html: bool = False):
    print(f"Sending email to {to_email} | Subject: {subject}")

    msg = MIMEMultipart()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html" if is_html else "plain"))

    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.send_message(msg)
        print(f"Email sent successfully to {to_email}")
    except Exception as e:
        print(f"Email sending failed to {to_email}: {e}")
        raise


def send_low_stock_email(to_email: str, product_title: str, sku_code: str, stock_qty: int):
    subject = "Low Stock Alert"
    body = f"""
Product: {product_title}
SKU: {sku_code}
Current Stock: {stock_qty}

This product is running low.
Please restock soon.
"""
    _send_email(to_email, subject, body)


def send_out_of_stock_email(to_email: str, product_title: str, sku_code: str):
    subject = "Out Of Stock Alert"
    body = f"""
Product: {product_title}
SKU: {sku_code}

This product is now OUT OF STOCK.
It has been unpublished automatically.
"""
    _send_email(to_email, subject, body)


def send_daily_stock_summary_email(to_email: str, seller_name: str, rows: list[dict]):
    subject = "Daily Stock Summary"

    lines = [f"Hello {seller_name},", "", "Here is your daily stock summary:", ""]

    for row in rows:
        lines.append(
            f"- Product: {row['product_title']} | SKU: {row['sku_code']} | Stock: {row['stock_qty']}"
        )

    lines.append("")
    lines.append("Please review your inventory levels.")

    body = "\n".join(lines)
    _send_email(to_email, subject, body)