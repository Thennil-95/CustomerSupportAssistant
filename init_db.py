# init_db.py
import sqlite3
from datetime import date, timedelta

def main():
    conn = sqlite3.connect("support.db")
    cur = conn.cursor()

    # Drop old tables (for re-run convenience)
    cur.execute("DROP TABLE IF EXISTS faq")
    cur.execute("DROP TABLE IF EXISTS policies")
    cur.execute("DROP TABLE IF EXISTS orders")

    # Create tables
    cur.execute("""
    CREATE TABLE faq (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        question TEXT NOT NULL,
        answer TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE policies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT NOT NULL UNIQUE,
        status TEXT NOT NULL,
        expected_delivery TEXT NOT NULL,
        last_update TEXT NOT NULL
    )
    """)

    # Seed policies
    cur.executemany("""
    INSERT INTO policies (category, title, content) VALUES (?, ?, ?)
    """, [
        ("Return Policy", "Standard Returns",
         "You can return items within 14 days of purchase in original condition with receipt."),
        ("Return Policy", "Exchange Policy",
         "Exchanges are allowed within 14 days for unused items with tags attached."),
    ])

    # Seed FAQ
    cur.executemany("""
    INSERT INTO faq (category, question, answer) VALUES (?, ?, ?)
    """, [
        ("FAQ", "Do you ship internationally?",
         "Yes, we ship to most countries. Shipping fees apply based on destination."),
        ("FAQ", "How long does shipping take?",
         "Shipping usually takes 3–7 business days depending on your location."),
        ("Order Tracking", "How do I track my order?",
         "Use your order ID on the tracking page. Example formats: 12345 or ORD-98765."),
    ])

    # Seed orders
    today = date.today()
    cur.executemany("""
    INSERT INTO orders (order_id, status, expected_delivery, last_update) VALUES (?, ?, ?, ?)
    """, [
        ("12345", "In Transit", str(today + timedelta(days=2)), str(today)),
        ("ORD-98765", "Delivered", str(today - timedelta(days=1)), str(today - timedelta(days=1))),
        ("555666", "Processing", str(today + timedelta(days=5)), str(today)),
    ])

    conn.commit()
    conn.close()
    print("✅ Database 'support.db' created and seeded with faq, policies, and orders.")

if __name__ == "__main__":
    main()
