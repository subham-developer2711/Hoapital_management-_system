import mysql.connector
import os

DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'user': os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASSWORD', '1234'),
    'database': os.environ.get('DB_NAME', 'hospital_db'),
}


def get_db_connection():
    """Create and return a new MySQL database connection."""
    conn = mysql.connector.connect(**DB_CONFIG)
    return conn
