import os
import sqlite3
import hashlib
import secrets
import hmac
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "prj_coffeeshop.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 20000")
    return conn


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_password(password):
    salt = secrets.token_hex(16)
    iterations = 310000
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(password, stored_password):
    try:
        parts = stored_password.split("$")
        if len(parts) != 4:
            return hmac.compare_digest(password, stored_password), True
        algorithm, iterations, salt, saved_hash = parts
        if algorithm != "pbkdf2_sha256":
            return False, False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)
        ).hex()
        return hmac.compare_digest(digest, saved_hash), False
    except (ValueError, AttributeError, TypeError):
        return False, False


def init_db():
    """Create missing tables and safely add the order-items table.

    Existing users, products, and transaction records are not deleted or reset.
    """
    with db_session() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            firstname VARCHAR(50) NOT NULL,
            lastname VARCHAR(50) NOT NULL,
            password VARCHAR(255) NOT NULL,
            role TEXT CHECK(role IN ('admin','staff')) DEFAULT 'staff',
            status TEXT CHECK(status IN ('pending','approved')) DEFAULT 'pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name VARCHAR(50) NOT NULL UNIQUE,
            description TEXT
        );
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            product_name VARCHAR(100) NOT NULL,
            description TEXT,
            price REAL NOT NULL CHECK(price >= 0),
            availability TEXT CHECK(availability IN ('Available','Unavailable')) DEFAULT 'Available',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        );
        CREATE TABLE IF NOT EXISTS ingredients (
            ingredient_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ingredient_name VARCHAR(100) NOT NULL UNIQUE,
            quantity REAL NOT NULL DEFAULT 0 CHECK(quantity >= 0),
            unit VARCHAR(20) NOT NULL,
            minimum_stock REAL NOT NULL DEFAULT 0 CHECK(minimum_stock >= 0),
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS recipe_items (
            recipe_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            ingredient_id INTEGER NOT NULL,
            quantity_used REAL NOT NULL CHECK(quantity_used > 0),
            FOREIGN KEY(product_id) REFERENCES products(product_id),
            FOREIGN KEY(ingredient_id) REFERENCES ingredients(ingredient_id),
            UNIQUE(product_id, ingredient_id)
        );
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            cashier_id INTEGER NOT NULL,
            order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            discount REAL NOT NULL DEFAULT 0 CHECK(discount >= 0),
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            amount_received REAL NOT NULL CHECK(amount_received >= 0),
            change_amount REAL NOT NULL CHECK(change_amount >= 0),
            payment_method TEXT CHECK(payment_method IN ('Cash','GCash','Card')) DEFAULT 'Cash',
            status TEXT CHECK(status IN ('Completed','Voided')) DEFAULT 'Completed',
            FOREIGN KEY(cashier_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            line_total REAL NOT NULL CHECK(line_total >= 0),
            FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products(product_id)
        );
        CREATE TABLE IF NOT EXISTS cash_sessions (
            session_id INTEGER PRIMARY KEY AUTOINCREMENT,
            cashier_id INTEGER NOT NULL,
            opening_cash REAL NOT NULL CHECK(opening_cash >= 0),
            expected_cash REAL DEFAULT 0,
            actual_cash REAL DEFAULT 0,
            cash_difference REAL DEFAULT 0,
            opened_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            closed_at DATETIME,
            status TEXT CHECK(status IN ('Open','Closed')) DEFAULT 'Open',
            FOREIGN KEY(cashier_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_name VARCHAR(100) NOT NULL,
            contact_number VARCHAR(30),
            email VARCHAR(100),
            address TEXT
        );
        CREATE TABLE IF NOT EXISTS purchases (
            purchase_id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            purchase_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            status TEXT CHECK(status IN ('Pending','Received','Cancelled')) DEFAULT 'Received',
            FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS purchase_items (
            purchase_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL,
            ingredient_id INTEGER NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            unit_cost REAL NOT NULL CHECK(unit_cost >= 0),
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            FOREIGN KEY(purchase_id) REFERENCES purchases(purchase_id),
            FOREIGN KEY(ingredient_id) REFERENCES ingredients(ingredient_id)
        );
        CREATE TABLE IF NOT EXISTS waste_logs (
            waste_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ingredient_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            reason TEXT NOT NULL,
            estimated_cost REAL DEFAULT 0 CHECK(estimated_cost >= 0),
            logged_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(ingredient_id) REFERENCES ingredients(ingredient_id),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS stock_movements (
            movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ingredient_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            movement_type TEXT CHECK(movement_type IN ('Stock In','Stock Out','Adjustment')) NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            reason TEXT,
            movement_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(ingredient_id) REFERENCES ingredients(ingredient_id),
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS activity_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity TEXT NOT NULL,
            description TEXT,
            activity_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        );
        """)

        # Older copies may not have these two user columns.
        user_cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)")}
        if "status" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'approved'")
        if "created_at" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN created_at DATETIME")
            conn.execute("UPDATE users SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")

        # Do not create a predictable default admin account. Keep existing accounts intact.


def log_activity(user_id, activity, description=""):
    with db_session() as conn:
        conn.execute(
            "INSERT INTO activity_logs(user_id, activity, description) VALUES(?,?,?)",
            (user_id, activity, description)
        )


def verify_user(firstname, password):
    if not firstname or not password:
        return None
    with db_session() as conn:
        user = conn.execute(
            """SELECT user_id, firstname, password, role, status
               FROM users WHERE firstname = ? COLLATE NOCASE
               ORDER BY user_id LIMIT 1""",
            (firstname.strip(),)
        ).fetchone()
        if not user:
            return None
        valid, old_plain = verify_password(password, user["password"])
        if not valid or user["status"] != "approved":
            return None
        if old_plain:
            conn.execute(
                "UPDATE users SET password=? WHERE user_id=?",
                (hash_password(password), user["user_id"])
            )
        return (user["user_id"], user["firstname"], user["role"], user["status"])


def get_login_status(firstname):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT status FROM users WHERE firstname=? COLLATE NOCASE ORDER BY user_id LIMIT 1",
            (firstname.strip(),)
        ).fetchone()
    return row["status"] if row else None


def create_user(firstname, lastname, password, role="staff"):
    if role != "staff" or not firstname.strip() or not lastname.strip() or len(password) < 8:
        return False
    try:
        with db_session() as conn:
            conn.execute(
                """INSERT INTO users(firstname, lastname, password, role, status)
                   VALUES(?,?,?,'staff','pending')""",
                (firstname.strip(), lastname.strip(), hash_password(password))
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_conn():
    return get_connection()
