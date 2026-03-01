import os
import hmac
import hashlib
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, auth

router = APIRouter(prefix="/api/payments", tags=["payments"])

# Razorpay test keys – replace with real keys from dashboard.razorpay.com
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "rzp_test_DEMO_KEY")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "DEMO_SECRET")
TEST_MODE = RAZORPAY_KEY_ID.startswith("rzp_test_DEMO")


def _get_razorpay_client():
    if TEST_MODE:
        return None
    try:
        import razorpay
        return razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
    except Exception:
        return None


@router.post("/create-order")
def create_payment_order(
    data: schemas.PaymentCreateOrder,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_auth)
):
    order = db.query(models.Order).filter(
        models.Order.id == data.order_id,
        models.Order.user_id == current_user.id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.is_paid:
        raise HTTPException(status_code=400, detail="Order already paid")

    amount_paise = int(order.total * 100)  # Razorpay uses paise

    if TEST_MODE:
        # Demo mode: return a fake Razorpay order without hitting the API
        fake_rzp_order_id = f"order_demo_{order.id}"
        order.razorpay_order_id = fake_rzp_order_id
        db.commit()
        return {
            "razorpay_order_id": fake_rzp_order_id,
            "amount": amount_paise,
            "currency": "INR",
            "key": RAZORPAY_KEY_ID,
            "test_mode": True
        }

    client = _get_razorpay_client()
    rzp_order = client.order.create({
        "amount": amount_paise,
        "currency": "INR",
        "receipt": f"order_{order.id}",
        "notes": {"order_id": str(order.id)}
    })
    order.razorpay_order_id = rzp_order["id"]
    db.commit()
    return {
        "razorpay_order_id": rzp_order["id"],
        "amount": amount_paise,
        "currency": "INR",
        "key": RAZORPAY_KEY_ID,
        "test_mode": False
    }


@router.post("/verify")
def verify_payment(
    data: schemas.PaymentVerify,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_auth)
):
    order = db.query(models.Order).filter(
        models.Order.id == data.order_id,
        models.Order.user_id == current_user.id
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if TEST_MODE:
        # Demo mode: accept any payment ID and mark as paid
        order.is_paid = True
        order.payment_id = data.razorpay_payment_id
        order.status = "processing"
        db.commit()
        return {"success": True, "message": "Payment verified (test mode)"}

    # Production: verify HMAC signature
    body = f"{data.razorpay_order_id}|{data.razorpay_payment_id}"
    expected_sig = hmac.new(
        RAZORPAY_KEY_SECRET.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_sig, data.razorpay_signature):
        raise HTTPException(status_code=400, detail="Payment signature verification failed")

    order.is_paid = True
    order.payment_id = data.razorpay_payment_id
    order.status = "processing"
    db.commit()
    return {"success": True, "message": "Payment verified successfully"}


@router.get("/key")
def get_razorpay_key():
    """Expose public key ID to frontend."""
    return {"key": RAZORPAY_KEY_ID, "test_mode": TEST_MODE}
