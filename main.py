from fastapi import FastAPI, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from dotenv import load_dotenv
load_dotenv()  # Load .env before anything else
from database import engine, get_db

import models
from routers import users, products, orders, payments
from routers import oauth as oauth_router


# Create all DB tables on startup
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="InstaShop API",
    description="E-Commerce platform for Instagram sellers",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files & templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# API Routers
app.include_router(users.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(oauth_router.router)



# ─── Page Routes (Jinja2 rendered) ────────────────────────────────────────────

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/product/{product_id}")
def product_detail(request: Request, product_id: int):
    return templates.TemplateResponse("product.html", {"request": request, "product_id": product_id})


@app.get("/cart")
def cart(request: Request):
    return templates.TemplateResponse("cart.html", {"request": request})


@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/orders")
def orders_page(request: Request):
    return templates.TemplateResponse("orders.html", {"request": request})


@app.get("/admin")
def admin_dashboard(request: Request):
    return templates.TemplateResponse("admin/dashboard.html", {"request": request})


@app.get("/admin/products")
def admin_products(request: Request):
    return templates.TemplateResponse("admin/products.html", {"request": request})


@app.get("/admin/orders")
def admin_orders(request: Request):
    return templates.TemplateResponse("admin/orders.html", {"request": request})


@app.get("/admin/customers")
def admin_customers(request: Request):
    return templates.TemplateResponse("admin/customers.html", {"request": request})


# ─── Stats API for Dashboard ──────────────────────────────────────────────────

@app.get("/api/admin/stats")
def admin_stats(db: Session = Depends(get_db)):
    from auth import require_admin
    total_products = db.query(models.Product).count()
    total_orders = db.query(models.Order).count()
    total_customers = db.query(models.User).filter(models.User.role == "customer").count()
    total_revenue = db.query(models.Order).filter(models.Order.is_paid == True).all()
    revenue = sum(o.total for o in total_revenue)
    recent_orders = db.query(models.Order).order_by(models.Order.created_at.desc()).limit(5).all()
    return {
        "total_products": total_products,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "total_revenue": round(revenue, 2),
        "recent_orders": [
            {
                "id": o.id,
                "total": o.total,
                "status": o.status,
                "is_paid": o.is_paid,
                "created_at": o.created_at.isoformat()
            } for o in recent_orders
        ]
    }


@app.get("/api/admin/customers")
def admin_customers_api(db: Session = Depends(get_db)):
    users = db.query(models.User).filter(models.User.role == "customer").all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "phone": u.phone,
            "created_at": u.created_at.isoformat(),
            "order_count": len(u.orders)
        } for u in users
    ]
