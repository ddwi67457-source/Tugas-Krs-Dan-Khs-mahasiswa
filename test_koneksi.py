"""
test_koneksi.py - Menguji koneksi Python ke MySQL
Modul 1 - Langkah 9
"""
from db_config import get_connection
import mysql.connector

try:
    conn = get_connection()
    if conn.is_connected():
        info = conn.get_server_info()
        cursor = conn.cursor()
        cursor.execute("SELECT DATABASE();")
        db = cursor.fetchone()
        cursor.execute("SHOW TABLES;")
        tables = cursor.fetchall()
        print("=" * 45)
        print("  HASIL UJI KONEKSI DATABASE")
        print("=" * 45)
        print(f"  Status       : BERHASIL ✓")
        print(f"  MySQL Versi  : {info}")
        print(f"  Database     : {db[0]}")
        print(f"  Tabel yang tersedia:")
        for t in tables:
            print(f"    - {t[0]}")
        print("=" * 45)
        conn.close()
except mysql.connector.Error as e:
    print(f"Koneksi gagal: {e}")
