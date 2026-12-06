import os
import mysql.connector


def get_connection():
    password = os.getenv("WATERWISE_DB_PASSWORD")
    user = os.getenv("WATERWISE_DB_USER")

    if not password or not user:
        raise RuntimeError(
            "Set WATERWISE_DB_USER and WATERWISE_DB_PASSWORD before starting WaterWise."
        )

    return mysql.connector.connect(
        host=os.getenv("WATERWISE_DB_HOST", "localhost"),
        user=user,
        password=password,
        database=os.getenv("WATERWISE_DB_NAME", "waterwise_db"),
    )


def test_connection():
    connection = None
    try:
        connection = get_connection()
        if connection.is_connected():
            print("MySQL connection successful!")
            return True
    except mysql.connector.Error as error:
        print("MySQL connection failed:", error)
        return False
    finally:
        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    test_connection()
