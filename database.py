import sqlite3


def get_connection():
  return sqlite3.connect("prj_coffeeshop.db", check_same_thread=False)


def init_db():
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            firstname VARCHAR(50) NOT NULL,
            lastname VARCHAR(50) NOT NULL,
            password VARCHAR(255) NOT NULL,
            role TEXT CHECK(role IN ('admin', 'staff')) DEFAULT 'staff',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
  conn.commit()
  conn.close()


def verify_user(firstname, password):
  conn = get_connection()
  cursor = conn.cursor()
  cursor.execute(
      "SELECT user_id, firstname, role FROM users WHERE firstname = ? AND"
      " password = ?",
      (firstname, password),
  )
  user = cursor.fetchone()
  conn.close()
  return user


def create_user(firstname, lastname, password, role="staff"):
  conn = get_connection()
  cursor = conn.cursor()
  try:
    cursor.execute(
        "INSERT INTO users (firstname, lastname, password, role) VALUES (?, ?,"
        " ?, ?)",
        (firstname, lastname, password, role),
    )
    conn.commit()
    return True
  except Exception:
    return False
  finally:
    conn.close()
