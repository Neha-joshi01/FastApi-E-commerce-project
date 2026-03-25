from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.sku import Sku
from app.models.product_variant import ProductVariant
from app.models.product import Product
from app.models.seller import Seller
from app.models.communication_log import CommunicationLog
from datetime import datetime, timedelta

from app.utils.email_utils import (
    send_low_stock_email,
    send_out_of_stock_email,
    send_daily_stock_summary_email,
)


def check_low_and_out_of_stock():
    db: Session = SessionLocal()
    processed_count = 0

    try:
        skus = db.query(Sku).all()

        for sku in skus:
            variant = (
                db.query(ProductVariant)
                .filter(ProductVariant.id == sku.variant_id)
                .first()
            )
            if not variant:
                continue

            product = (
                db.query(Product)
                .filter(Product.id == variant.product_id)
                .first()
            )
            if not product:
                continue

            seller = (
                db.query(Seller)
                .filter(Seller.id == sku.seller_id)
                .first()
            )
            if not seller or not seller.email:
                continue


            if sku.stock_qty == 0:
                if not sku.out_of_stock_alert_sent:
                    subject = "Out Of Stock Alert"
                    body = (
                        f"Product '{product.title}' with SKU '{sku.sku_code}' "
                        f"is out of stock."
                    )

                    try:
                        send_out_of_stock_email(
                            seller.email,
                            product.title,
                            sku.sku_code,
                        )

                        log = CommunicationLog(
                            communication_type="OUT_OF_STOCK",
                            email_destination=seller.email,
                            product_title=product.title,
                            sku_code=sku.sku_code,
                            subject=subject,
                            body=body,
                            status="SENT",
                            error_message=None,
                            created_by="SYSTEM",
                            updated_by="SYSTEM",
                        )
                    except Exception as e:
                        log = CommunicationLog(
                            communication_type="OUT_OF_STOCK",
                            email_destination=seller.email,
                            product_title=product.title,
                            sku_code=sku.sku_code,
                            subject=subject,
                            body=body,
                            status="FAILED",
                            error_message=str(e),
                            created_by="SYSTEM",
                            updated_by="SYSTEM",
                        )
                        db.add(log)
                        db.commit()
                        raise

                    db.add(log)

                    sku.out_of_stock_alert_sent = True
                    sku.low_stock_alert_sent = True
                    product.is_published = False
                    processed_count += 1

            # 2. LOW STOCK
            elif 0 < sku.stock_qty <= sku.low_stock_threshold:
                send_email = False

                if sku.last_low_stock_email_at is None:
                    send_email = True
                else:
                    if datetime.utcnow() - sku.last_low_stock_email_at >= timedelta(days=1):
                        send_email = True

                if send_email:
                    subject = "Low Stock Alert"
                    body = (
                        f"Product '{product.title}' with SKU '{sku.sku_code}' "
                        f"has low stock. Remaining quantity: {sku.stock_qty}."
                    )

                    try:
                        send_low_stock_email(
                            seller.email,
                            product.title,
                            sku.sku_code,
                            sku.stock_qty,
                        )

                        log = CommunicationLog(
                            communication_type="LOW_STOCK",
                            email_destination=seller.email,
                            product_title=product.title,
                            sku_code=sku.sku_code,
                            subject=subject,
                            body=body,
                            status="SENT",
                            error_message=None,
                            created_by="SYSTEM",
                            updated_by="SYSTEM",
                        )
                    except Exception as e:
                        log = CommunicationLog(
                            communication_type="LOW_STOCK",
                            email_destination=seller.email,
                            product_title=product.title,
                            sku_code=sku.sku_code,
                            subject=subject,
                            body=body,
                            status="FAILED",
                            error_message=str(e),
                            created_by="SYSTEM",
                            updated_by="SYSTEM",
                        )
                        db.add(log)
                        db.commit()
                        raise

                    db.add(log)

                    sku.low_stock_alert_sent = True
                    sku.out_of_stock_alert_sent = False
                    sku.last_low_stock_email_at = datetime.utcnow()
                    processed_count += 1

            # 3. NORMAL STOCK
            else:
                sku.low_stock_alert_sent = False
                sku.out_of_stock_alert_sent = False
                sku.last_low_stock_email_at = None

        db.commit()
        return processed_count

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def send_daily_stock_summary():
    db: Session = SessionLocal()
    processed_count = 0

    try:
        sellers = db.query(Seller).all()

        for seller in sellers:
            if not seller.email:
                continue

            skus = db.query(Sku).filter(Sku.seller_id == seller.id).all()
            if not skus:
                continue

            summary_rows = []

            for sku in skus:
                variant = (
                    db.query(ProductVariant)
                    .filter(ProductVariant.id == sku.variant_id)
                    .first()
                )
                if not variant:
                    continue

                product = (
                    db.query(Product)
                    .filter(Product.id == variant.product_id)
                    .first()
                )
                if not product:
                    continue

                summary_rows.append(
                    {
                        "product_title": product.title,
                        "sku_code": sku.sku_code,
                        "stock_qty": sku.stock_qty,
                    }
                )

            if summary_rows:
                subject = "Daily Stock Summary"
                body_lines = [
                    f"{row['product_title']} | {row['sku_code']} | Stock: {row['stock_qty']}"
                    for row in summary_rows
                ]
                body = "\n".join(body_lines)

                try:
                    send_daily_stock_summary_email(
                        seller.email,
                        seller.name,
                        summary_rows,
                    )

                    log = CommunicationLog(
                        communication_type="DAILY_SUMMARY",
                        email_destination=seller.email,
                        product_title=None,
                        sku_code=None,
                        subject=subject,
                        body=body,
                        status="SENT",
                        error_message=None,
                        created_by="SYSTEM",
                        updated_by="SYSTEM",
                    )
                except Exception as e:
                    log = CommunicationLog(
                        communication_type="DAILY_SUMMARY",
                        email_destination=seller.email,
                        product_title=None,
                        sku_code=None,
                        subject=subject,
                        body=body,
                        status="FAILED",
                        error_message=str(e),
                        created_by="SYSTEM",
                        updated_by="SYSTEM",
                    )
                    db.add(log)
                    db.commit()
                    raise

                db.add(log)
                processed_count += 1

        db.commit()
        return processed_count

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()