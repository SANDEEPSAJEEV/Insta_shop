"""
Seed the database with demo data:
- 1 admin user
- 12 demo products across 4 categories
"""
import sys
from database import SessionLocal, engine
import models, auth

models.Base.metadata.create_all(bind=engine)

DEMO_PRODUCTS = [
    # Clothing
    {"name": "Floral Wrap Dress", "category": "Clothing", "price": 899, "mrp": 1499,
     "stock": 50, "description": "Stunning floral wrap dress perfect for summer outings. Lightweight and breathable fabric.",
     "image_url": "https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?w=500&q=80",
     "tags": "dress,floral,summer,women", "variants": {"sizes": ["XS", "S", "M", "L", "XL"]}},
    {"name": "Oversized Graphic Tee", "category": "Clothing", "price": 499, "mrp": 799,
     "stock": 100, "description": "Trendy oversized tee with bold graphic print. Unisex fit, premium cotton.",
     "image_url": "https://images.unsplash.com/photo-1576566588028-4147f3842f27?w=500&q=80",
     "tags": "tshirt,unisex,graphic,casual", "variants": {"sizes": ["S", "M", "L", "XL", "XXL"], "colors": ["Black", "White", "Grey"]}},
    {"name": "High-Waist Palazzo Set", "category": "Clothing", "price": 1199, "mrp": 1999,
     "stock": 30, "description": "Elegant palazzo set with a crop top and wide-leg pants. Perfect for festive occasions.",
     "image_url": "https://images.unsplash.com/photo-1594938298603-c8148c4dae35?w=500&q=80",
     "tags": "palazzo,set,festive,ethnic", "variants": {"sizes": ["S", "M", "L", "XL"]}},
    {"name": "Denim Jacket", "category": "Clothing", "price": 1599, "mrp": 2499,
     "stock": 40, "description": "Classic blue denim jacket that never goes out of style. Heavy-duty stitching, multiple pockets.",
     "image_url": "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=500&q=80",
     "tags": "denim,jacket,unisex,casual", "variants": {"sizes": ["S", "M", "L", "XL"]}},

    # Accessories
    {"name": "Boho Layered Necklace Set", "category": "Accessories", "price": 349, "mrp": 599,
     "stock": 80, "description": "Gold-tone layered necklace set with bohemian charms. Tarnish resistant.",
     "image_url": "https://images.unsplash.com/photo-1515562141207-7a88fb7ce338?w=500&q=80",
     "tags": "necklace,gold,boho,jewellery"},
    {"name": "Canvas Tote Bag", "category": "Accessories", "price": 399, "mrp": 699,
     "stock": 60, "description": "Spacious canvas tote with quirky printed designs. Eco-friendly and sturdy.",
     "image_url": "https://images.unsplash.com/photo-1544816155-12df9643f363?w=500&q=80",
     "tags": "bag,tote,canvas,eco", "variants": {"colors": ["Natural", "Black", "Olive"]}},
    {"name": "Scrunchie Set (5-pack)", "category": "Accessories", "price": 199, "mrp": 349,
     "stock": 150, "description": "Soft velvet and satin scrunchies in 5 trending colours. Gentle on hair.",
     "image_url": "https://images.unsplash.com/photo-1583394293948-5aa26ba54302?w=500&q=80",
     "tags": "scrunchie,hair,accessories,set"},

    # Beauty
    {"name": "Rose Glow Face Serum", "category": "Beauty", "price": 699, "mrp": 999,
     "stock": 70, "description": "Vitamin C-infused rose hip face serum for radiant, even-toned skin. Dermatologist tested.",
     "image_url": "https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?w=500&q=80",
     "tags": "serum,skincare,vitamin-c,rose"},
    {"name": "Matte Lip Combo (3 shades)", "category": "Beauty", "price": 449, "mrp": 749,
     "stock": 90, "description": "Long-lasting matte liquid lipstick trio in Nude, Berry, and Red. 12-hour wear.",
     "image_url": "https://images.unsplash.com/photo-1586495777744-4e6232bf2e78?w=500&q=80",
     "tags": "lipstick,matte,beauty,makeup"},

    # Home & Decor
    {"name": "Macramé Wall Hanging", "category": "Home & Decor", "price": 799, "mrp": 1299,
     "stock": 25, "description": "Handcrafted bohemian macramé wall hanging. Adds warmth and texture to any room.",
     "image_url": "https://images.unsplash.com/photo-1558168813-08bf70a2af27?w=500&q=80",
     "tags": "macrame,decor,boho,handmade"},
    {"name": "Scented Soy Candle Set", "category": "Home & Decor", "price": 599, "mrp": 899,
     "stock": 45, "description": "Set of 3 hand-poured soy wax candles – Lavender, Vanilla, and Sandalwood. 40-hour burn.",
     "image_url": "https://images.unsplash.com/photo-1602143407151-7111542de6e8?w=500&q=80",
     "tags": "candle,soy,scented,home"},
    {"name": "Ceramic Planter Set", "category": "Home & Decor", "price": 899, "mrp": 1499,
     "stock": 35, "description": "Set of 3 minimalist white ceramic planters with drainage holes. Perfect for succulents.",
     "image_url": "https://images.unsplash.com/photo-1485955900006-10f4d324d411?w=500&q=80",
     "tags": "planter,ceramic,home,plants"},
]


def seed():
    db = SessionLocal()

    # Check if already seeded
    if db.query(models.User).count() > 0:
        print("✅ Database already seeded. Skipping.")
        db.close()
        return

    # Create admin
    admin = models.User(
        name="Admin",
        email="admin@instashop.com",
        hashed_password=auth.hash_password("Admin@123"),
        role="admin",
        phone="9999999999"
    )
    db.add(admin)

    # Create demo customer
    customer = models.User(
        name="Demo Customer",
        email="customer@instashop.com",
        hashed_password=auth.hash_password("Customer@123"),
        role="customer",
        phone="8888888888"
    )
    db.add(customer)

    # Create products
    for p in DEMO_PRODUCTS:
        db.add(models.Product(**p))

    db.commit()
    print("🌱 Seeded database with 1 admin, 1 demo customer, and 12 products.")
    print("\n🔑 Credentials:")
    print("   Admin:    admin@instashop.com  /  Admin@123")
    print("   Customer: customer@instashop.com  /  Customer@123")
    db.close()


if __name__ == "__main__":
    seed()
