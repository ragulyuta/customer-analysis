import csv
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Mysql@123",    
    "port": 3306,
}
DB_NAME = "customer_analysis"

SCHEMA_SQL = """
CREATE DATABASE IF NOT EXISTS customer_analysis;
USE customer_analysis;

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id   INT PRIMARY KEY,
    name          VARCHAR(100),
    email         VARCHAR(150) UNIQUE,
    city          VARCHAR(50),
    signup_date   DATE,
    gender        CHAR(1)
);

CREATE TABLE products (
    product_id    INT PRIMARY KEY,
    product_name  VARCHAR(100),
    category      VARCHAR(50),
    unit_price    DECIMAL(10,2)
);

CREATE TABLE orders (
    order_id      INT PRIMARY KEY,
    customer_id   INT,
    order_date    DATE,
    status        VARCHAR(20),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE order_items (
    order_item_id INT PRIMARY KEY,
    order_id      INT,
    product_id    INT,
    quantity      INT,
    unit_price    DECIMAL(10,2),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);
"""


def run_schema(cursor):
    for statement in SCHEMA_SQL.split(";"):
        statement = statement.strip()
        if statement:
            cursor.execute(statement)


def load_csv(cursor, path, insert_sql, row_transform, batch_size=500):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        batch = []
        total = 0
        for row in reader:
            batch.append(row_transform(row))
            if len(batch) >= batch_size:
                cursor.executemany(insert_sql, batch)
                total += len(batch)
                batch = []
        if batch:
            cursor.executemany(insert_sql, batch)
            total += len(batch)
    return total


def main():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        print(f"Could not connect to MySQL: {e}")
        print("Check that MySQL is running in XAMPP and DB_CONFIG matches your setup.")
        return

    cursor = conn.cursor()

    print("Creating schema...")
    run_schema(cursor)
    cursor.execute(f"USE {DB_NAME}")
    conn.commit()

    print("Loading customers...")
    n = load_csv(
        cursor, "customers.csv",
        "INSERT INTO customers (customer_id, name, email, city, signup_date, gender) VALUES (%s,%s,%s,%s,%s,%s)",
        lambda r: (r["customer_id"], r["name"], r["email"], r["city"], r["signup_date"], r["gender"])
    )
    conn.commit()
    print(f"  {n} rows inserted.")

    print("Loading products...")
    n = load_csv(
        cursor, "products.csv",
        "INSERT INTO products (product_id, product_name, category, unit_price) VALUES (%s,%s,%s,%s)",
        lambda r: (r["product_id"], r["product_name"], r["category"], r["unit_price"])
    )
    conn.commit()
    print(f"  {n} rows inserted.")

    print("Loading orders...")
    n = load_csv(
        cursor, "orders.csv",
        "INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (%s,%s,%s,%s)",
        lambda r: (r["order_id"], r["customer_id"], r["order_date"], r["status"])
    )
    conn.commit()
    print(f"  {n} rows inserted.")

    print("Loading order_items...")
    n = load_csv(
        cursor, "order_items.csv",
        "INSERT INTO order_items (order_item_id, order_id, product_id, quantity, unit_price) VALUES (%s,%s,%s,%s,%s)",
        lambda r: (r["order_item_id"], r["order_id"], r["product_id"], r["quantity"], r["unit_price"])
    )
    conn.commit()
    print(f"  {n} rows inserted.")

    cursor.close()
    conn.close()
    print("\nAll data loaded into MySQL database 'customer_analysis'.")
    print("You can now run analysis_queries.sql directly in phpMyAdmin or MySQL CLI.")


if __name__ == "__main__":
    main()