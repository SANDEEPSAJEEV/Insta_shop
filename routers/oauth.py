"""
Production-grade OAuth, OTP, and Forgot-Password router for InstaShop.

All external services (Google, Microsoft, Twilio, SMTP) degrade gracefully to
TEST MODE when credentials are missing from .env — the app runs fully without
any API keys.
"""
import os
import random
import hashlib
import secrets
import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from database import get_db
import models, schemas, auth

router = APIRouter(prefix="/api/auth", tags=["auth-extended"])

# ─── Config (read from .env via main.py startup) ─────────────────────────────
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
MICROSOFT_CLIENT_ID = os.getenv("MICROSOFT_CLIENT_ID", "")
MICROSOFT_CLIENT_SECRET = os.getenv("MICROSOFT_CLIENT_SECRET", "")
MICROSOFT_TENANT_ID = os.getenv("MICROSOFT_TENANT_ID", "common")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "InstaShop <noreply@instashop.com>")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:8000")

TEST_MODE_OTP = not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER)
TEST_MODE_EMAIL = not (SMTP_USER and SMTP_PASS)
TEST_MODE_GOOGLE = not (GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)
TEST_MODE_MICROSOFT = not (MICROSOFT_CLIENT_ID and MICROSOFT_CLIENT_SECRET)


# ─── Helper: Find or Create User from OAuth Profile ──────────────────────────
def _get_or_create_oauth_user(db: Session, provider: str, provider_user_id: str,
                               email: str, name: str) -> models.User:
    # Check if this OAuth account already exists
    oauth_acct = db.query(models.OAuthAccount).filter(
        models.OAuthAccount.provider == provider,
        models.OAuthAccount.provider_user_id == provider_user_id
    ).first()

    if oauth_acct:
        return oauth_acct.user

    # Check if a user with this email already exists → link their account
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        # Create a brand-new user
        user = models.User(
            name=name,
            email=email,
            hashed_password=auth.hash_password(secrets.token_hex(32)),  # random unusable password
            role="customer"
        )
        db.add(user)
        db.flush()

    # Create the OAuth link
    link = models.OAuthAccount(
        user_id=user.id,
        provider=provider,
        provider_user_id=provider_user_id,
        provider_email=email
    )
    db.add(link)
    db.commit()
    db.refresh(user)
    return user


# ─── GOOGLE OAUTH ─────────────────────────────────────────────────────────────
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"

@router.get("/google")
async def google_login(request: Request):
    if TEST_MODE_GOOGLE:
        return RedirectResponse(url="/api/auth/google/demo")
    import urllib.parse
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": f"{FRONTEND_URL}/api/auth/google/callback",
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account"
    }
    return RedirectResponse(url=f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}")


@router.get("/google/demo")
async def google_demo_login(db: Session = Depends(get_db)):
    """TEST MODE: Auto-login with a dummy Google account."""
    user = _get_or_create_oauth_user(
        db, "google", "demo_google_12345",
        "demo.google@gmail.com", "Google Demo User"
    )
    token = auth.create_access_token({"sub": user.email})
    # Return JS redirect with token stored before redirect
    html = f"""<html><body><script>
    localStorage.setItem('token', '{token}');
    localStorage.setItem('user', JSON.stringify({{
        id: {user.id}, name: '{user.name}', email: '{user.email}',
        role: '{user.role}', phone: null, created_at: '{user.created_at.isoformat()}'
    }}));
    alert('✅ TEST MODE: Logged in as Google Demo User\\n(Real Google login needs GOOGLE_CLIENT_ID in .env)');
    window.location.href = '/';
    </script></body></html>"""
    return HTMLResponse(html)


@router.get("/google/callback")
async def google_callback(code: str, db: Session = Depends(get_db)):
    """Production: Exchange OAuth code for tokens, get user profile."""
    import httpx, urllib.parse
    try:
        async with httpx.AsyncClient() as client:
            token_resp = await client.post(GOOGLE_TOKEN_URL, data={
                "code": code,
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uri": f"{FRONTEND_URL}/api/auth/google/callback",
                "grant_type": "authorization_code"
            })
            tokens = token_resp.json()
            if "error" in tokens:
                raise HTTPException(400, tokens.get("error_description", "OAuth error"))

            user_resp = await client.get(GOOGLE_USERINFO_URL,
                                         headers={"Authorization": f"Bearer {tokens['access_token']}"})
            profile = user_resp.json()

        user = _get_or_create_oauth_user(
            db, "google", profile["sub"], profile["email"], profile.get("name", "Google User")
        )
        token = auth.create_access_token({"sub": user.email})
        html = f"""<html><body><script>
        localStorage.setItem('token', '{token}');
        localStorage.setItem('user', JSON.stringify({{
            id: {user.id}, name: '{user.name}', email: '{user.email}',
            role: '{user.role}', phone: null, created_at: '{user.created_at.isoformat()}'
        }}));
        window.location.href = '/';
        </script></body></html>"""
        return HTMLResponse(html)
    except Exception as e:
        return RedirectResponse(f"/login?error=google_failed")


# ─── MICROSOFT OAUTH ──────────────────────────────────────────────────────────
@router.get("/microsoft")
async def microsoft_login():
    if TEST_MODE_MICROSOFT:
        return RedirectResponse(url="/api/auth/microsoft/demo")
    import urllib.parse
    params = {
        "client_id": MICROSOFT_CLIENT_ID,
        "redirect_uri": f"{FRONTEND_URL}/api/auth/microsoft/callback",
        "response_type": "code",
        "scope": "openid email profile",
        "response_mode": "query"
    }
    ms_auth_url = f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/oauth2/v2.0/authorize"
    return RedirectResponse(url=f"{ms_auth_url}?{urllib.parse.urlencode(params)}")


@router.get("/microsoft/demo")
async def microsoft_demo_login(db: Session = Depends(get_db)):
    """TEST MODE: Auto-login with a dummy Microsoft account."""
    user = _get_or_create_oauth_user(
        db, "microsoft", "demo_ms_67890",
        "demo.microsoft@outlook.com", "Microsoft Demo User"
    )
    token = auth.create_access_token({"sub": user.email})
    html = f"""<html><body><script>
    localStorage.setItem('token', '{token}');
    localStorage.setItem('user', JSON.stringify({{
        id: {user.id}, name: '{user.name}', email: '{user.email}',
        role: '{user.role}', phone: null, created_at: '{user.created_at.isoformat()}'
    }}));
    alert('✅ TEST MODE: Logged in as Microsoft Demo User\\n(Real Microsoft login needs MICROSOFT_CLIENT_ID in .env)');
    window.location.href = '/';
    </script></body></html>"""
    return HTMLResponse(html)


@router.get("/microsoft/callback")
async def microsoft_callback(code: str, db: Session = Depends(get_db)):
    import httpx
    try:
        ms_token_url = f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/oauth2/v2.0/token"
        async with httpx.AsyncClient() as client:
            token_resp = await client.post(ms_token_url, data={
                "code": code,
                "client_id": MICROSOFT_CLIENT_ID,
                "client_secret": MICROSOFT_CLIENT_SECRET,
                "redirect_uri": f"{FRONTEND_URL}/api/auth/microsoft/callback",
                "grant_type": "authorization_code"
            })
            tokens = token_resp.json()
            if "error" in tokens:
                raise HTTPException(400, tokens.get("error_description", "OAuth error"))
            user_resp = await client.get("https://graph.microsoft.com/v1.0/me",
                                         headers={"Authorization": f"Bearer {tokens['access_token']}"})
            profile = user_resp.json()

        user = _get_or_create_oauth_user(
            db, "microsoft", profile["id"],
            profile.get("mail") or profile.get("userPrincipalName", ""),
            profile.get("displayName", "Microsoft User")
        )
        token = auth.create_access_token({"sub": user.email})
        html = f"""<html><body><script>
        localStorage.setItem('token', '{token}');
        localStorage.setItem('user', JSON.stringify({{
            id: {user.id}, name: '{user.name}', email: '{user.email}',
            role: '{user.role}', phone: null, created_at: '{user.created_at.isoformat()}'
        }}));
        window.location.href = '/';
        </script></body></html>"""
        return HTMLResponse(html)
    except Exception:
        return RedirectResponse("/login?error=microsoft_failed")


# ─── MOBILE OTP ───────────────────────────────────────────────────────────────
def _generate_otp() -> str:
    return str(random.randint(100000, 999999))


def _send_sms_otp(phone: str, otp: str):
    """Send OTP via Twilio. Falls back to console log in test mode."""
    if TEST_MODE_OTP:
        print(f"\n{'='*50}")
        print(f"📱 OTP TEST MODE — Phone: {phone}")
        print(f"🔑 OTP Code: {otp}")
        print(f"{'='*50}\n")
        return
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=f"Your InstaShop OTP is: {otp}. Valid for 10 minutes.",
            from_=TWILIO_PHONE_NUMBER,
            to=phone
        )
    except Exception as e:
        print(f"Twilio error: {e}")
        raise HTTPException(500, "Failed to send OTP. Please try again.")


@router.post("/otp/send")
async def send_otp(data: schemas.OTPSend, background: BackgroundTasks,
                   db: Session = Depends(get_db)):
    phone = data.phone.strip()
    if not phone.startswith("+"):
        # Auto-prefix India code if no country code given
        phone = "+91" + phone.lstrip("0")

    # Invalidate any existing unused OTPs for this phone
    db.query(models.OTPCode).filter(
        models.OTPCode.phone == phone,
        models.OTPCode.is_used == False
    ).update({"is_used": True})
    db.commit()

    otp = _generate_otp()
    expires = datetime.utcnow() + timedelta(minutes=10)
    otp_record = models.OTPCode(phone=phone, code=otp, expires_at=expires)
    db.add(otp_record)
    db.commit()

    background.add_task(_send_sms_otp, phone, otp)

    response = {"message": f"OTP sent to {phone}", "test_mode": TEST_MODE_OTP}
    if TEST_MODE_OTP:
        response["otp_preview"] = otp  # Only exposed in test mode
    return response


@router.post("/otp/verify", response_model=schemas.Token)
async def verify_otp(data: schemas.OTPVerify, db: Session = Depends(get_db)):
    phone = data.phone.strip()
    if not phone.startswith("+"):
        phone = "+91" + phone.lstrip("0")

    otp_record = db.query(models.OTPCode).filter(
        models.OTPCode.phone == phone,
        models.OTPCode.code == data.code,
        models.OTPCode.is_used == False,
        models.OTPCode.expires_at > datetime.utcnow()
    ).first()

    if not otp_record:
        raise HTTPException(400, "Invalid or expired OTP")

    otp_record.is_used = True
    db.commit()

    # Find or create user by phone
    user = db.query(models.User).filter(models.User.phone == phone).first()
    if not user:
        name = (data.name or "").strip() or f"User {phone[-4:]}"
        fake_email = f"phone_{phone.replace('+', '').replace(' ', '')}@instashop.internal"
        user = models.User(
            name=name,
            email=fake_email,
            hashed_password=auth.hash_password(secrets.token_hex(32)),
            phone=phone,
            role="customer"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = auth.create_access_token({"sub": user.email})
    return {"access_token": token, "token_type": "bearer", "user": user}


# ─── FORGOT PASSWORD ──────────────────────────────────────────────────────────
def _send_reset_email(email: str, name: str, reset_url: str):
    """Send password reset email. Falls back to console log in test mode."""
    if TEST_MODE_EMAIL:
        print(f"\n{'='*60}")
        print(f"📧 EMAIL TEST MODE — To: {email}")
        print(f"🔗 Reset URL: {reset_url}")
        print(f"{'='*60}\n")
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Reset your InstaShop password"
        msg["From"] = EMAIL_FROM
        msg["To"] = email

        html_body = f"""
        <div style="font-family:Inter,sans-serif;max-width:500px;margin:0 auto;padding:32px;background:#1a1a24;border-radius:16px;color:#f5f5f7;">
          <h2 style="color:#FF385C;margin-bottom:8px;">Password Reset</h2>
          <p>Hi {name},</p>
          <p>You requested a password reset for your InstaShop account. Click the button below:</p>
          <a href="{reset_url}" style="display:inline-block;background:#FF385C;color:#fff;padding:14px 28px;border-radius:10px;text-decoration:none;font-weight:700;margin:20px 0;">
            Reset My Password
          </a>
          <p style="color:#a0a0b0;font-size:13px;">This link expires in 15 minutes. If you didn't request this, you can ignore this email.</p>
        </div>"""

        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, email, msg.as_string())
    except Exception as e:
        print(f"SMTP error: {e}")


@router.post("/forgot-password")
async def forgot_password(data: schemas.ForgotPassword, background: BackgroundTasks,
                           db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == data.email).first()

    # Always return success to avoid email enumeration attacks
    response = {"message": "If that email is registered, a reset link has been sent.",
                "test_mode": TEST_MODE_EMAIL}

    if not user:
        return response

    # Invalidate old tokens
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.user_id == user.id,
        models.PasswordResetToken.is_used == False
    ).update({"is_used": True})
    db.commit()

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    expires = datetime.utcnow() + timedelta(minutes=15)

    reset_record = models.PasswordResetToken(
        user_id=user.id, token_hash=token_hash, expires_at=expires
    )
    db.add(reset_record)
    db.commit()

    reset_url = f"{FRONTEND_URL}/reset-password?token={raw_token}"
    background.add_task(_send_reset_email, user.email, user.name, reset_url)

    if TEST_MODE_EMAIL:
        response["reset_url_preview"] = reset_url  # Only in test mode
    return response


@router.post("/reset-password")
async def reset_password(data: schemas.ResetPassword, db: Session = Depends(get_db)):
    if len(data.new_password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters")

    token_hash = hashlib.sha256(data.token.encode()).hexdigest()
    record = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == token_hash,
        models.PasswordResetToken.is_used == False,
        models.PasswordResetToken.expires_at > datetime.utcnow()
    ).first()

    if not record:
        raise HTTPException(400, "Reset link is invalid or has expired")

    record.is_used = True
    user = db.query(models.User).filter(models.User.id == record.user_id).first()
    user.hashed_password = auth.hash_password(data.new_password)
    db.commit()

    return {"message": "Password updated successfully. You can now log in."}
