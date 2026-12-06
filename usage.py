
from datetime import datetime
import database


def save_record(record):
    connection = None
    cursor = None

    try:
        connection = database.get_connection()
        cursor = connection.cursor()

        usage_date = datetime.strptime(
            record["date"], "%d-%m-%Y"
        ).date()

        query = """
            INSERT INTO usage_records
            (usage_date, category, usage_litres)
            VALUES (%s, %s, %s)
        """

        values = (
            usage_date,
            record["category"],
            record["usage"]
        )

        cursor.execute(query, values)
        connection.commit()

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def load_records(usage_records):
    connection = None
    cursor = None

    try:
        connection = database.get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT usage_date, category, usage_litres
            FROM usage_records
            ORDER BY usage_date, id
        """)

        usage_records.clear()

        for row in cursor.fetchall():
            record = {
                "date": row[0].strftime("%d-%m-%Y"),
                "category": row[1],
                "usage": float(row[2])
            }

            usage_records.append(record)

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def add_usage(usage_records):
    print()
    print("========== ADD WATER USAGE ==========")

    date = input("Enter date (DD-MM-YYYY): ")

    try:
        datetime.strptime(date, "%d-%m-%Y")
    except ValueError:
        print("Invalid date. Please use DD-MM-YYYY format.")
        return

    categories = [
        "Bathing", "Kitchen", "Laundry", "Toilet",
        "Gardening", "Cleaning", "Other"
    ]

    print("\nWater Usage Categories")

    for number, category in enumerate(categories, start=1):
        print(f"{number}. {category}")

    try:
        category_choice = int(input("Enter category number: "))
    except ValueError:
        print("Invalid category number.")
        return

    if category_choice < 1 or category_choice > 7:
        print("Invalid category. Please select a number from 1 to 7.")
        return

    category = categories[category_choice - 1]

    try:
        usage = float(input("Enter water usage in litres: "))
    except ValueError:
        print("Invalid water usage. Please enter a number.")
        return

    if usage <= 0:
        print("Water usage must be greater than 0.")
        return

    record = {
        "date": date,
        "category": category,
        "usage": usage
    }

    save_record(record)
    usage_records.append(record)

    print("Water usage record saved successfully!")


def view_usage(usage_records):
    print()
    print("========== WATER USAGE RECORDS ==========")

    if len(usage_records) == 0:
        print("No water usage records found.")
        return

    for record in usage_records:
        print("Date:", record["date"])
        print("Category:", record["category"])
        print("Usage:", record["usage"], "Litres")
        print("----------------------------------------")


def calculate_total(usage_records):
    total = 0

    for record in usage_records:
        total += record["usage"]

    return total


def analyze_usage(usage_records):
    if len(usage_records) == 0:
        return {}, "", 0

    category_totals = {}

    for record in usage_records:
        category = record["category"]
        usage = record["usage"]

        if category in category_totals:
            category_totals[category] += usage
        else:
            category_totals[category] = usage

    highest_category = max(
        category_totals,
        key=category_totals.get
    )

    highest_usage = category_totals[highest_category]

    return category_totals, highest_category, highest_usage
