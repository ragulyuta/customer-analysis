import random
import sqlite3
from datetime import datetime, timedelta
from faker import Faker
import pandas as pd

fake = Faker()
random.seed(42)
Faker.seed(42)

N_CUSTOMERS = 1000
N_PRODUCTS = 600
N_ORDERS = 8000
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2026, 12, 31)

CITIES = ["Coimbatore", "Chennai", "Bengaluru", "Hyderabad", "Mumbai", "Delhi", "Pune", "Kochi"]
CATEGORIES = ["Electronics", "Fashion", "Home & Kitchen", "Beauty", "Sports", "Books", "Grocery"]

customers = []
for cid in range(1, N_CUSTOMERS + 1):
    signup_date = fake.date_between(start_date=START_DATE, end_date=END_DATE - timedelta(days=30))
    customers.append({
        "customer_id": cid,
        "name": fake.name(),
        "email": fake.unique.email(),
        "city": random.choice(CITIES),
        "signup_date": signup_date,
        "gender": random.choice(["M", "F"])
    })
df_customers = pd.DataFrame(customers)

products = []
for pid in range(1, N_PRODUCTS + 1):
    category = random.choice(CATEGORIES)
    products.append({
        "product_id": pid,
        "product_name": f"{category[:4].upper()}-{fake.word().capitalize()}-{pid}",
        "category": category,
        "unit_price": round(random.uniform(150, 15000), 2)
    })
df_products = pd.DataFrame(products)

profiles = {}
for c in customers:
    r = random.random()
    if r < 0.25:
        profiles[c["customer_id"]] = "loyal"
    elif r < 0.55:
        profiles[c["customer_id"]] = "onetime"
    else:
        profiles[c["customer_id"]] = "regular"

orders = []
order_items = []
order_id = 1
item_id = 1

for c in customers:
    cid = c["customer_id"]
    profile = profiles[cid]
    signup = datetime.combine(c["signup_date"], datetime.min.time())

    if profile == "onetime":
        n_orders = 1
    elif profile == "loyal":
        n_orders = random.randint(8, 20)
    else:
        n_orders = random.randint(2, 6)

    last_date = signup
    for _ in range(n_orders):
        gap_days = random.randint(5, 90) if profile == "loyal" else random.randint(20, 200)
        order_date = last_date + timedelta(days=gap_days)
        if order_date > END_DATE:
            break
        last_date = order_date

        orders.append({
            "order_id": order_id,
            "customer_id": cid,
            "order_date": order_date.date(),
            "status": random.choices(["Completed", "Cancelled", "Returned"], weights=[0.88, 0.07, 0.05])[0]
        })

        n_items = random.randint(1, 4)
        chosen_products = random.sample(products, n_items)
        for p in chosen_products:
            qty = random.randint(1, 3)
            order_items.append({
                "order_item_id": item_id,
                "order_id": order_id,
                "product_id": p["product_id"],
                "quantity": qty,
                "unit_price": p["unit_price"]
            })
            item_id += 1

        order_id += 1

df_orders = pd.DataFrame(orders)
df_order_items = pd.DataFrame(order_items)

df_customers.to_csv("customers.csv", index=False)
df_products.to_csv("products.csv", index=False)
df_orders.to_csv("orders.csv", index=False)
df_order_items.to_csv("order_items.csv", index=False)