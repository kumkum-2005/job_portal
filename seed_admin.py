"""
Run this once after creating the database (schema.sql) to set a real,
properly-hashed password for the default admin account.

    python seed_admin.py

Login afterwards with:
    email:    admin@college.edu
    password: admin123
"""
import mysql.connector
from werkzeug.security import generate_password_hash
from config import Config


def main():
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        port=Config.MYSQL_PORT,
    )
    cursor = conn.cursor()

    hashed = generate_password_hash("admin123")
    cursor.execute(
        "UPDATE users SET password_hash = %s WHERE email = %s",
        (hashed, "admin@college.edu"),
    )
    conn.commit()
    print(f"Updated {cursor.rowcount} row(s). Admin password is now 'admin123'.")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
