"""
db_config.py - Modul koneksi database MySQL untuk Aplikasi KRS-KHS
Modul 1: Koneksi Python ke MySQL
"""
import mysql.connector
from mysql.connector import Error


def get_connection():
    """Mengembalikan koneksi ke database dbakademik."""
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="dbakademik"
    )


def test_koneksi():
    """Menguji koneksi ke database MySQL."""
    try:
        conn = get_connection()
        if conn.is_connected():
            info = conn.get_server_info()
            print(f"Koneksi ke database berhasil.")
            print(f"MySQL Server versi: {info}")
            cursor = conn.cursor()
            cursor.execute("SELECT DATABASE();")
            db = cursor.fetchone()
            print(f"Database aktif: {db[0]}")
            conn.close()
            return True
    except Error as e:
        print(f"Koneksi gagal: {e}")
        return False


if __name__ == "__main__":
    test_koneksi()
