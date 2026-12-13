"""
Synthetic E-commerce Dataset Generator
Generates realistic products, users, and interaction data.
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

# Seed for reproducibility
np.random.seed(42)

# ─── Configuration ────────────────────────────────────────────────────────────
NUM_USERS = 500
NUM_PRODUCTS = 200
NUM_INTERACTIONS = 5000
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

# ─── Product catalog definition ──────────────────────────────────────────────
CATEGORIES = {
    "Electronics": {
        "prefixes": ["Smart", "Pro", "Ultra", "Wireless", "Portable", "Premium"],
        "items": ["Laptop", "Headphones", "Speaker", "Tablet", "Smartwatch",
                  "Camera", "Monitor", "Keyboard", "Mouse", "Charger",
                  "Power Bank", "Earbuds", "Drone", "TV", "Projector",
                  "Router", "SSD Drive", "Webcam", "Microphone", "Hub"],
        "price_range": (29.99, 1499.99),
        "desc_templates": [
            "High-performance {item} with advanced features and sleek design.",
            "Latest generation {item} featuring cutting-edge technology.",
            "Premium quality {item} built for professionals and enthusiasts.",
            "Compact and powerful {item} with long battery life.",
        ],
    },
    "Fashion": {
        "prefixes": ["Classic", "Modern", "Elegant", "Casual", "Designer", "Vintage"],
        "items": ["T-Shirt", "Jeans", "Jacket", "Sneakers", "Dress",
                  "Hoodie", "Blazer", "Sunglasses", "Watch", "Backpack",
                  "Wallet", "Belt", "Scarf", "Boots", "Cap",
                  "Polo Shirt", "Shorts", "Cardigan", "Sandals", "Handbag"],
        "price_range": (14.99, 299.99),
        "desc_templates": [
            "Stylish {item} crafted from premium materials for everyday wear.",
            "Trendy {item} that combines comfort with contemporary style.",
            "Timeless {item} designed for versatility and durability.",
            "Fashion-forward {item} perfect for any occasion.",
        ],
    },
    "Home & Kitchen": {
        "prefixes": ["Deluxe", "Essential", "Professional", "Compact", "Modern", "Eco"],
        "items": ["Blender", "Coffee Maker", "Air Fryer", "Toaster", "Knife Set",
                  "Cookware Set", "Vacuum Cleaner", "Pillow Set", "Bed Sheets", "Lamp",
                  "Candle Set", "Storage Bins", "Cutting Board", "Dish Set", "Towel Set",
                  "Plant Pot", "Wall Art", "Rug", "Curtains", "Clock"],
        "price_range": (9.99, 399.99),
        "desc_templates": [
            "Premium {item} that elevates your home living experience.",
            "Durable and stylish {item} for the modern kitchen.",
            "Space-saving {item} with elegant design and functionality.",
            "High-quality {item} made with sustainable materials.",
        ],
    },
    "Sports": {
        "prefixes": ["Pro", "Elite", "Training", "Outdoor", "Performance", "Athletic"],
        "items": ["Yoga Mat", "Running Shoes", "Dumbbell Set", "Resistance Bands",
                  "Water Bottle", "Fitness Tracker", "Jump Rope", "Gym Bag",
                  "Foam Roller", "Tennis Racket", "Basketball", "Soccer Ball",
                  "Cycling Gloves", "Swim Goggles", "Hiking Backpack",
                  "Compression Socks", "Ankle Weights", "Pull-Up Bar",
                  "Exercise Ball", "Skipping Rope"],
        "price_range": (7.99, 199.99),
        "desc_templates": [
            "Professional-grade {item} designed for peak athletic performance.",
            "Durable {item} built to withstand intense training sessions.",
            "Lightweight and ergonomic {item} for maximum comfort during workouts.",
            "Competition-ready {item} trusted by athletes worldwide.",
        ],
    },
    "Books": {
        "prefixes": ["The Art of", "Mastering", "Introduction to", "Advanced", "Complete Guide to", "Essential"],
        "items": ["Python Programming", "Machine Learning", "Data Science",
                  "Web Development", "Cooking", "Photography", "Business Strategy",
                  "Personal Finance", "Psychology", "History",
                  "Science Fiction Novel", "Mystery Thriller", "Self-Help Guide",
                  "Travel Adventures", "Philosophy", "Biography",
                  "Graphic Design", "Music Theory", "Gardening", "Meditation"],
        "price_range": (8.99, 59.99),
        "desc_templates": [
            "Comprehensive guide to {item} for beginners and experts alike.",
            "Bestselling book on {item} with practical insights and examples.",
            "Award-winning exploration of {item} that will change your perspective.",
            "In-depth coverage of {item} with real-world case studies.",
        ],
    },
    "Beauty": {
        "prefixes": ["Natural", "Luxury", "Organic", "Professional", "Premium", "Hydrating"],
        "items": ["Face Cream", "Shampoo", "Perfume", "Lipstick", "Foundation",
                  "Sunscreen", "Hair Oil", "Body Lotion", "Eye Cream", "Serum",
                  "Face Mask", "Nail Polish", "Makeup Brush Set", "Cleanser",
                  "Toner", "Moisturizer", "Concealer", "Blush", "Mascara", "Hair Spray"],
        "price_range": (5.99, 89.99),
        "desc_templates": [
            "Luxurious {item} formulated with natural ingredients for radiant results.",
            "Dermatologist-recommended {item} suitable for all skin types.",
            "Long-lasting {item} that delivers professional-quality results at home.",
            "Gentle yet effective {item} enriched with vitamins and antioxidants.",
        ],
    },
    "Toys": {
        "prefixes": ["Super", "Magic", "Adventure", "Creative", "Educational", "Fun"],
        "items": ["Building Blocks", "Puzzle Set", "Board Game", "Action Figure",
                  "Dollhouse", "Remote Control Car", "Art Kit", "Science Kit",
                  "Stuffed Animal", "Card Game", "Toy Robot", "Craft Set",
                  "Musical Instrument Set", "Play Kitchen", "Outdoor Play Set",
                  "Magic Kit", "Dinosaur Set", "Train Set", "Telescope", "Microscope"],
        "price_range": (9.99, 79.99),
        "desc_templates": [
            "Engaging {item} that sparks creativity and imagination in children.",
            "Safe and durable {item} designed for hours of educational fun.",
            "Award-winning {item} loved by kids and parents alike.",
            "Interactive {item} that promotes learning through play.",
        ],
    },
    "Grocery": {
        "prefixes": ["Organic", "Premium", "Artisanal", "Farm-Fresh", "Gourmet", "Natural"],
        "items": ["Coffee Beans", "Olive Oil", "Honey", "Dark Chocolate", "Green Tea",
                  "Protein Bars", "Nut Mix", "Pasta Set", "Spice Collection", "Granola",
                  "Dried Fruits", "Rice Variety Pack", "Coconut Oil", "Apple Cider Vinegar",
                  "Quinoa", "Almond Butter", "Matcha Powder", "Oat Milk", "Trail Mix",
                  "Snack Box"],
        "price_range": (4.99, 49.99),
        "desc_templates": [
            "Premium {item} sourced from the finest suppliers worldwide.",
            "Organic and sustainably produced {item} for health-conscious consumers.",
            "Delicious {item} crafted with traditional methods and modern quality standards.",
            "Nutrient-rich {item} perfect for a healthy and balanced lifestyle.",
        ],
    },
    "Automotive": {
        "prefixes": ["Premium", "Heavy-Duty", "Universal", "Professional", "High-Performance", "All-Weather"],
        "items": ["Car Cover", "Dash Cam", "Phone Mount", "Seat Covers", "Floor Mats",
                  "Tire Inflator", "Jump Starter", "Car Vacuum", "Sun Shade", "Trunk Organizer",
                  "Steering Wheel Cover", "Air Freshener Set", "Tool Kit", "Wiper Blades",
                  "Battery Charger", "LED Headlights", "Car Wash Kit", "GPS Navigator",
                  "Backup Camera", "OBD2 Scanner"],
        "price_range": (9.99, 199.99),
        "desc_templates": [
            "Durable {item} engineered for long-lasting protection and performance.",
            "Easy-to-install {item} compatible with most vehicle makes and models.",
            "Premium automotive {item} that enhances your driving experience.",
            "Weather-resistant {item} built to withstand extreme conditions.",
        ],
    },
    "Health": {
        "prefixes": ["Natural", "Clinical", "Advanced", "Daily", "Premium", "Essential"],
        "items": ["Vitamin D Supplement", "Probiotic Capsules", "Fish Oil", "Multivitamin",
                  "Blood Pressure Monitor", "Digital Thermometer", "First Aid Kit",
                  "Massage Gun", "Posture Corrector", "Sleep Aid",
                  "Protein Powder", "Collagen Peptides", "Electrolyte Mix",
                  "Omega-3 Softgels", "Zinc Tablets", "Iron Supplement",
                  "Melatonin Gummies", "Turmeric Capsules", "Magnesium Powder",
                  "Immune Booster"],
        "price_range": (8.99, 89.99),
        "desc_templates": [
            "Clinically tested {item} for optimal health and wellness support.",
            "High-potency {item} made with pharmaceutical-grade ingredients.",
            "Doctor-recommended {item} backed by scientific research.",
            "All-natural {item} free from artificial additives and preservatives.",
        ],
    },
}


def generate_products() -> pd.DataFrame:
    """Generate a product catalog with realistic names, categories, and descriptions."""
    products = []
    product_id = 0
    categories = list(CATEGORIES.keys())

    # Distribute products across categories (20 per category = 200 total)
    for category in categories:
        cat_info = CATEGORIES[category]
        for item in cat_info["items"]:
            prefix = np.random.choice(cat_info["prefixes"])
            product_name = f"{prefix} {item}"
            description = np.random.choice(cat_info["desc_templates"]).format(item=item.lower())
            price = round(np.random.uniform(*cat_info["price_range"]), 2)

            products.append({
                "product_id": product_id,
                "product_name": product_name,
                "category": category,
                "description": description,
                "price": price,
            })
            product_id += 1

    return pd.DataFrame(products)


def generate_users(num_users: int, categories: list) -> dict:
    """
    Generate user profiles with category preferences.
    Each user favors 2-3 categories, which will bias their ratings.
    """
    user_profiles = {}
    for user_id in range(num_users):
        num_preferred = np.random.choice([2, 3])
        preferred_cats = list(np.random.choice(categories, size=num_preferred, replace=False))
        user_profiles[user_id] = preferred_cats
    return user_profiles


def generate_interactions(
    user_profiles: dict,
    products_df: pd.DataFrame,
    num_interactions: int,
) -> pd.DataFrame:
    """
    Generate realistic user-product interactions.
    Users rate products in their preferred categories higher (3-5),
    and other categories lower (1-4), with some noise.
    """
    interactions = []
    base_date = datetime(2024, 1, 1)

    # Build category → product_id mapping
    cat_to_products = products_df.groupby("category")["product_id"].apply(list).to_dict()
    all_product_ids = products_df["product_id"].tolist()
    categories = list(cat_to_products.keys())

    for _ in range(num_interactions):
        user_id = np.random.randint(0, len(user_profiles))
        preferred_cats = user_profiles[user_id]

        # 70% chance of interacting with preferred category
        if np.random.random() < 0.7:
            chosen_cat = np.random.choice(preferred_cats)
            product_id = int(np.random.choice(cat_to_products[chosen_cat]))
            # Higher ratings for preferred categories
            rating = int(np.clip(np.random.normal(4.0, 0.8), 1, 5))
        else:
            chosen_cat = np.random.choice(categories)
            product_id = int(np.random.choice(cat_to_products[chosen_cat]))
            # Lower/mixed ratings for non-preferred
            rating = int(np.clip(np.random.normal(2.8, 1.2), 1, 5))

        # Random timestamp within 2024
        days_offset = np.random.randint(0, 365)
        hours_offset = np.random.randint(0, 24)
        timestamp = base_date + timedelta(days=days_offset, hours=hours_offset)

        # Event type weighted: more views than purchases
        event_type = np.random.choice(
            ["view", "click", "purchase", "rating"],
            p=[0.4, 0.3, 0.15, 0.15],
        )

        interactions.append({
            "user_id": user_id,
            "product_id": product_id,
            "rating": rating,
            "event_type": event_type,
            "timestamp": timestamp.isoformat(),
        })

    return pd.DataFrame(interactions)


def generate_dataset():
    """Main function to generate and save the complete dataset."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("=" * 60)
    print("GENERATING SYNTHETIC E-COMMERCE DATASET")
    print("=" * 60)

    # 1. Generate products
    print(f"\n[INFO] Generating {NUM_PRODUCTS} products across {len(CATEGORIES)} categories...")
    products_df = generate_products()
    print(f"   Categories: {', '.join(products_df['category'].unique())}")
    print(f"   Price range: ${products_df['price'].min():.2f} - ${products_df['price'].max():.2f}")

    # 2. Generate user profiles
    print(f"\n[INFO] Generating {NUM_USERS} user profiles with category preferences...")
    user_profiles = generate_users(NUM_USERS, list(CATEGORIES.keys()))

    # 3. Generate interactions
    print(f"\n[INFO] Generating {NUM_INTERACTIONS} interactions...")
    interactions_df = generate_interactions(user_profiles, products_df, NUM_INTERACTIONS)
    print(f"   Event distribution:")
    for event, count in interactions_df["event_type"].value_counts().items():
        print(f"     {event}: {count}")
    print(f"   Rating distribution:")
    for rating, count in interactions_df["rating"].value_counts().sort_index().items():
        print(f"     Rating {rating}: {count}")

    # 4. Save raw data
    products_path = os.path.join(OUTPUT_DIR, "raw_products.csv")
    interactions_path = os.path.join(OUTPUT_DIR, "raw_interactions.csv")
    products_df.to_csv(products_path, index=False)
    interactions_df.to_csv(interactions_path, index=False)

    print(f"\n[SUCCESS] Saved raw data:")
    print(f"   {products_path}")
    print(f"   {interactions_path}")

    return products_df, interactions_df


if __name__ == "__main__":
    generate_dataset()
