from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime


# ─── Auth ────────────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    phone: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    phone: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut


# ─── Product ─────────────────────────────────────────────────────────────────
class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    category: str
    price: float
    mrp: float
    stock: int = 0
    image_url: Optional[str] = None
    tags: Optional[str] = None
    variants: Optional[Dict[str, Any]] = None
    is_active: bool = True


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    mrp: Optional[float] = None
    stock: Optional[int] = None
    image_url: Optional[str] = None
    tags: Optional[str] = None
    variants: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class ProductOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: str
    price: float
    mrp: float
    stock: int
    image_url: Optional[str]
    tags: Optional[str]
    variants: Optional[Dict[str, Any]]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Order ───────────────────────────────────────────────────────────────────
class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int


class AddressSchema(BaseModel):
    name: str
    phone: str
    line1: str
    city: str
    state: str
    pincode: str


class OrderCreate(BaseModel):
    items: List[OrderItemCreate]
    address: AddressSchema
    payment_method: str  # upi, card, netbanking, cod


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    quantity: int
    price_at_purchase: float
    product: ProductOut

    class Config:
        from_attributes = True


class OrderOut(BaseModel):
    id: int
    user_id: int
    total: float
    status: str
    address: Dict[str, Any]
    payment_method: Optional[str]
    payment_id: Optional[str]
    is_paid: bool
    created_at: datetime
    items: List[OrderItemOut]

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: str  # pending, processing, shipped, delivered, cancelled


# ─── Payment ─────────────────────────────────────────────────────────────────
class PaymentCreateOrder(BaseModel):
    order_id: int   # Our DB order ID


class PaymentVerify(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    order_id: int


# --- OTP / Phone Auth ---
class OTPSend(BaseModel):
    phone: str

class OTPVerify(BaseModel):
    phone: str
    code: str
    name: Optional[str] = None

# --- Forgot / Reset Password ---
class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    new_password: str
