import sqlite3
from contextlib import closing
from pathlib import Path

db_file = Path(__file__).with_name("pizza.db")

def create_tables():
    # три таблицы: меню, клиенты и заказы
    with closing(sqlite3.connect(db_file)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS menu (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price INTEGER NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                telegram_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                pizza_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                total INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'новый',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        pizzas = [
            (1, "Маргарита", 55000),
            (2, "Пепперони", 65000),
            (3, "Четыре сыра", 75000),
            (4, "Куриная", 60000)
        ]
        db.executemany(
            "INSERT OR IGNORE INTO menu (id, name, price) VALUES (?, ?, ?)",
            pizzas
        )
        db.commit()

def get_menu():
    with closing(sqlite3.connect(db_file)) as db:
        return db.execute("SELECT id, name, price FROM menu ORDER BY id").fetchall()

def get_pizza(pizza_id):
    with closing(sqlite3.connect(db_file)) as db:
        return db.execute(
            "SELECT id, name, price FROM menu WHERE id = ?", (pizza_id,)
        ).fetchone()

def save_order(user_id, name, phone, address, pizza, quantity, total):
    with closing(sqlite3.connect(db_file)) as db:
        # если клиент уже есть, обновляем его данные
        db.execute("""
            INSERT INTO clients (telegram_id, name, phone, address)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                name = excluded.name,
                phone = excluded.phone,
                address = excluded.address
        """, (user_id, name, phone, address))
        cursor = db.execute("""
            INSERT INTO orders (telegram_id, pizza_name, quantity, total)
            VALUES (?, ?, ?, ?)
        """, (user_id, pizza, quantity, total))
        db.commit()
        return cursor.lastrowid

def my_orders(user_id):
    with closing(sqlite3.connect(db_file)) as db:
        return db.execute("""
            SELECT id, pizza_name, quantity, total, status
            FROM orders WHERE telegram_id = ? ORDER BY id DESC LIMIT 10
        """, (user_id,)).fetchall()

def new_orders():
    with closing(sqlite3.connect(db_file)) as db:
        return db.execute("""
            SELECT orders.id, clients.name, clients.phone, clients.address,
                   orders.pizza_name, orders.quantity, orders.total
            FROM orders JOIN clients ON orders.telegram_id = clients.telegram_id
            WHERE orders.status = 'новый'
            ORDER BY orders.id
        """).fetchall()

def finish_order(order_id):
    with closing(sqlite3.connect(db_file)) as db:
        cursor = db.execute(
            "UPDATE orders SET status = 'готов' WHERE id = ? AND status = 'новый'",
            (order_id,)
        )
        db.commit()
        return cursor.rowcount > 0
