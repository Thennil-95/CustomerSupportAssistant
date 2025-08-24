import sqlite3

# Connect to your existing database
conn = sqlite3.connect("support.db")
cursor = conn.cursor()

# List all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tables in the database:", tables)

# Example: Show all rows in each table
for table_name in tables:
    print(f"\nData in table '{table_name[0]}':")
    cursor.execute(f"SELECT * FROM {table_name[0]};")
    rows = cursor.fetchall()
    for row in rows:
        print(row)

conn.close()
