import sqlite3


def get_connection():
  return sqlite3.connect("prj_coffeeshop.db", check_same_thread=False)


def init_db():
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute("PRAGMA foreign_keys = ON")

  cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            firstname VARCHAR(50) NOT NULL,
            lastname VARCHAR(50) NOT NULL,
            password VARCHAR(255) NOT NULL,
            role TEXT CHECK(role IN ('admin', 'staff')) DEFAULT 'staff',
            status TEXT CHECK(status IN ('pending', 'approved')) DEFAULT 'pending',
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
            availability TEXT CHECK(availability IN ('Available', 'Unavailable')) DEFAULT 'Available',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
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
            FOREIGN KEY (product_id) REFERENCES products(product_id),
            FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id),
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
            payment_method TEXT CHECK(payment_method IN ('Cash', 'GCash', 'Card')) DEFAULT 'Cash',
            status TEXT CHECK(status IN ('Completed', 'Voided')) DEFAULT 'Completed',
            FOREIGN KEY (cashier_id) REFERENCES users(user_id)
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
            status TEXT CHECK(status IN ('Open', 'Closed')) DEFAULT 'Open',
            FOREIGN KEY (cashier_id) REFERENCES users(user_id)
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
            status TEXT CHECK(status IN ('Pending', 'Received', 'Cancelled')) DEFAULT 'Received',
            FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS purchase_items (
            purchase_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_id INTEGER NOT NULL,
            ingredient_id INTEGER NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            unit_cost REAL NOT NULL CHECK(unit_cost >= 0),
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            FOREIGN KEY (purchase_id) REFERENCES purchases(purchase_id),
            FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id)
        );

        CREATE TABLE IF NOT EXISTS waste_logs (
            waste_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ingredient_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            reason TEXT NOT NULL,
            estimated_cost REAL DEFAULT 0 CHECK(estimated_cost >= 0),
            logged_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS stock_movements (
            movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ingredient_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            movement_type TEXT CHECK(movement_type IN ('Stock In', 'Stock Out', 'Adjustment')) NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            reason TEXT,
            movement_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ingredient_id) REFERENCES ingredients(ingredient_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS activity_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity TEXT NOT NULL,
            description TEXT,
            activity_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );
    """)

  # Safe migration if an older prj_coffeeshop.db already exists without 'status'
  cursor.execute("PRAGMA table_info(users)")
  columns = [col[1] for col in cursor.fetchall()]
  if "status" not in columns:
    cursor.execute(
        "ALTER TABLE users ADD COLUMN status TEXT CHECK(status IN ('pending',"
        " 'approved')) DEFAULT 'approved'"
    )

  # Ensure a default approved Admin account exists
  cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
  if cursor.fetchone()[0] == 0:
    cursor.execute(
        "INSERT INTO users (firstname, lastname, password, role, status)"
        " VALUES (?, ?, ?, ?, ?)",
        ("admin", "Owner", "1234", "admin", "approved"),
    )

  conn.commit()
  conn.close()


def verify_user(firstname, password):
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute(
      "SELECT user_id, firstname, role, status FROM users WHERE firstname = ?"
      " AND password = ?",
      (firstname, password),
  )
  user = cursor.fetchone()
  conn.close()
  return user  # Returns (user_id, firstname, role, status) or None


def create_user(firstname, lastname, password, role="staff"):
  conn = get_connection()
  cursor = conn.cursor()
  try:
    cursor.execute(
        "INSERT INTO users (firstname, lastname, password, role, status)"
        " VALUES (?, ?, ?, ?, 'pending')",
        (firstname, lastname, password, role),
    )
    conn.commit()
    return True
  except Exception:
    return False
  finally:
    conn.close()


def get_pending_accounts():
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute(
      "SELECT user_id, firstname, lastname, role, created_at FROM users WHERE"
      " status = 'pending'"
  )
  rows = cursor.fetchall()
  conn.close()
  return rows


def approve_account(user_id, admin_id=1):
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute(
      "UPDATE users SET status = 'approved' WHERE user_id = ?", (user_id,)
  )
  cursor.execute(
      "INSERT INTO activity_logs (user_id, activity, description) VALUES (?, ?,"
      " ?)",
      (admin_id, "Account Approved", f"Approved user_id {user_id}"),
  )
  conn.commit()
  conn.close()


def reject_account(user_id, admin_id=1):
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
  cursor.execute(
      "INSERT INTO activity_logs (user_id, activity, description) VALUES (?, ?,"
      " ?)",
      (admin_id, "Account Rejected", f"Rejected and removed user_id {user_id}"),
  )
  conn.commit()
  conn.close()
