
import sqlite3

DATABASE_NAME = "todo.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE_NAME)

    # Return database rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    return connection


def create_tables():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            priority TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            due_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()
