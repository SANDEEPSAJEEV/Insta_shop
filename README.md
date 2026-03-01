# 🛍️ InstaShop

A modern e-commerce platform built for Instagram sellers — powered by **FastAPI**, styled with a dark-mode UI, and ready to deploy with **Docker**.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?logo=fastapi)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🛒 **Storefront** | Product grid with category filters, search, sorting & quick add-to-cart |
| 🔐 **Auth** | Email/password, Google & Microsoft OAuth, Mobile OTP login |
| 💳 **Payments** | Razorpay integration with test-mode fallback |
| 📦 **Orders** | Full order lifecycle — place, track, manage with status updates |
| 🛡️ **Admin Panel** | Dashboard with stats, product CRUD, order management, customer list |
| 🔑 **Forgot Password** | Email-based reset flow with SMTP (test mode if no credentials) |
| 🐳 **Docker Ready** | One command to build & run anywhere |

### 🧪 Test Mode

All external services **degrade gracefully** when API keys are not configured:

- **OAuth** → Creates demo accounts instantly
- **Razorpay** → Fakes payment orders (no real charges)
- **Twilio SMS** → Shows OTP in API response & server console
- **SMTP Email** → Shows reset link in API response & server console

> You can run the entire app with **zero API keys** — everything works in test mode.

---

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone the repo
git clone https://github.com/SANDEEPSAJEEV/Insta_shop.git
cd Insta_shop

# Copy env template
cp .env.example .env

# Build & run
docker-compose up --build
```

Open **http://localhost:8000** 🎉

### Option 2: Run Locally

```bash
# Clone the repo
git clone https://github.com/SANDEEPSAJEEV/Insta_shop.git
cd Insta_shop

# Create & activate virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy env template
cp .env.example .env

# Seed the database with demo data
python seed.py

# Start the server
uvicorn main:app --reload
```

Open **http://127.0.0.1:8000** 🎉

---

## 🔑 Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| **Admin** | `admin@instashop.com` | `Admin@123` |
| **Customer** | `customer@instashop.com` | `Customer@123` |

---

## 📁 Project Structure

```
insta-shop/
├── main.py              # FastAPI app + page routes
├── database.py          # SQLAlchemy engine (SQLite)
├── models.py            # 7 ORM models
├── schemas.py           # Pydantic schemas
├── auth.py              # JWT + bcrypt + role guards
├── seed.py              # Demo data seeder
├── routers/
│   ├── users.py         # Register, login, /me
│   ├── products.py      # Product CRUD + search
│   ├── orders.py        # Order lifecycle
│   ├── payments.py      # Razorpay integration
│   └── oauth.py         # Google/Microsoft OAuth, OTP, forgot password
├── static/              # CSS + JS assets
├── templates/           # Jinja2 HTML templates
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## 🗄️ Database Schema

```
User ──< Order ──< OrderItem >── Product
User ──< OAuthAccount
User ──< PasswordResetToken
OTPCode (standalone)
```

- **User** — customers & admin (role-based)
- **Product** — name, price, MRP, stock, variants (JSON), category, tags
- **Order** — address (JSON), payment status, Razorpay IDs
- **OrderItem** — quantity, price at time of purchase
- **OAuthAccount** — links Google/Microsoft accounts to users
- **OTPCode** — 6-digit codes with 10-min expiry
- **PasswordResetToken** — hashed tokens with 15-min expiry

---

## ⚙️ Configuration

Copy `.env.example` to `.env` and fill in the values you need:

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | JWT signing key (change in production!) |
| `GOOGLE_CLIENT_ID` | Optional | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Optional | Google OAuth client secret |
| `MICROSOFT_CLIENT_ID` | Optional | Microsoft OAuth client ID |
| `MICROSOFT_CLIENT_SECRET` | Optional | Microsoft OAuth client secret |
| `TWILIO_ACCOUNT_SID` | Optional | Twilio SMS for OTP |
| `TWILIO_AUTH_TOKEN` | Optional | Twilio auth token |
| `TWILIO_PHONE_NUMBER` | Optional | Twilio sender phone |
| `SMTP_USER` | Optional | Email for password reset |
| `SMTP_PASS` | Optional | Email app password |
| `RAZORPAY_KEY_ID` | Optional | Razorpay key (leave blank for test mode) |
| `RAZORPAY_KEY_SECRET` | Optional | Razorpay secret |

> All optional fields default to **test mode** when left blank.

---

## 🛠️ API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register` | — | Create account |
| POST | `/api/auth/login` | — | Email/password login |
| GET | `/api/auth/me` | ✅ | Current user profile |
| GET | `/api/auth/google` | — | Google OAuth login |
| GET | `/api/auth/microsoft` | — | Microsoft OAuth login |
| POST | `/api/auth/otp/send` | — | Send OTP via SMS |
| POST | `/api/auth/otp/verify` | — | Verify OTP |
| POST | `/api/auth/forgot-password` | — | Request password reset |
| POST | `/api/auth/reset-password` | — | Reset password |
| GET | `/api/products` | — | List products (filter/search) |
| GET | `/api/products/{id}` | — | Product detail |
| POST | `/api/products` | Admin | Create product |
| PUT | `/api/products/{id}` | Admin | Update product |
| DELETE | `/api/products/{id}` | Admin | Delete product |
| POST | `/api/orders` | ✅ | Place order |
| GET | `/api/orders` | ✅ | List orders |
| GET | `/api/orders/{id}` | ✅ | Order detail |
| PATCH | `/api/orders/{id}/status` | Admin | Update order status |
| POST | `/api/payments/create-order` | ✅ | Create Razorpay order |
| POST | `/api/payments/verify` | ✅ | Verify payment |

Full interactive docs at **http://localhost:8000/docs** (Swagger UI).

---

## 🐳 Docker Details

```bash
# Build the image
docker build -t instashop .

# Run standalone
docker run -p 8000:8000 --env-file .env instashop

# Or with docker-compose (recommended)
docker-compose up --build

# Stop
docker-compose down
```

The Docker image:
- Uses **Python 3.11 slim** base
- Auto-seeds the database with demo data on first build
- Exposes port **8000**
- Persists data via Docker volume

---

## 📄 License

MIT License — feel free to use, modify, and distribute.

---

Built with ❤️ using FastAPI
