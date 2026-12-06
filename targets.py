
from datetime import datetime
import database


def load_target():
    connection = None
    cursor = None

    try:
        connection = database.get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT target_litres
            FROM daily_targets
            ORDER BY id DESC
            LIMIT 1
        """)

        result = cursor.fetchone()

        if result:
            return float(result[0])

        return 0

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def save_target(daily_target):
    connection = None
    cursor = None

    try:
        connection = database.get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id
            FROM daily_targets
            ORDER BY id DESC
            LIMIT 1
        """)

        result = cursor.fetchone()

        if result:
            cursor.execute("""
                UPDATE daily_targets
                SET target_litres = %s
                WHERE id = %s
            """, (daily_target, result[0]))

        else:
            cursor.execute("""
                INSERT INTO daily_targets (target_litres)
                VALUES (%s)
            """, (daily_target,))

        connection.commit()

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def check_target(daily_target, usage_records):
    if daily_target <= 0:
        return 0, 0, "Target not set"

    today = datetime.now().strftime("%d-%m-%Y")

    today_total = sum(
        record["usage"]
        for record in usage_records
        if record["date"] == today
    )

    if today_total <= daily_target:
        return today_total, daily_target - today_total, "Within Target"

    return today_total, today_total - daily_target, "Above Target"
