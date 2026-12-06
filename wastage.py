
from datetime import datetime
import database


def save_wastage(record):
    connection = None
    cursor = None

    try:
        connection = database.get_connection()
        cursor = connection.cursor()

        wastage_date = datetime.strptime(
            record["date"], "%d-%m-%Y"
        ).date()

        query = """
            INSERT INTO wastage_records
            (wastage_date, reason, wastage_litres)
            VALUES (%s, %s, %s)
        """

        values = (
            wastage_date,
            record["reason"],
            record["wastage"]
        )

        cursor.execute(query, values)
        connection.commit()

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def load_wastage(wastage_records):
    connection = None
    cursor = None

    try:
        connection = database.get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT wastage_date, reason, wastage_litres
            FROM wastage_records
            ORDER BY wastage_date, id
        """)

        wastage_records.clear()

        for row in cursor.fetchall():
            record = {
                "date": row[0].strftime("%d-%m-%Y"),
                "reason": row[1],
                "wastage": float(row[2])
            }

            wastage_records.append(record)

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def track_wastage(wastage_records):
    print("\n--- Track Water Wastage ---")

    date = input("Enter date (DD-MM-YYYY): ")

    try:
        datetime.strptime(date, "%d-%m-%Y")
    except ValueError:
        print("Invalid date. Please use DD-MM-YYYY format.")
        return

    reasons = [
        "Leakage", "Tap left running", "Overflow", "Other"
    ]

    print("\nSelect wastage reason:")

    for i, reason in enumerate(reasons, start=1):
        print(f"{i}. {reason}")

    try:
        choice = int(input("Enter your choice: "))

        if choice < 1 or choice > len(reasons):
            print("Invalid choice.")
            return

        reason = reasons[choice - 1]
        wastage = float(input("Enter wasted water in litres: "))

        if wastage <= 0:
            print("Wastage must be greater than zero.")
            return

        record = {
            "date": date,
            "reason": reason,
            "wastage": wastage
        }

        save_wastage(record)
        wastage_records.append(record)

        print("Water wastage record saved successfully.")

    except ValueError:
        print("Please enter valid input.")


def view_wastage(wastage_records):
    print("\n--- Water Wastage Records ---")

    if not wastage_records:
        print("No wastage records found.")
        return

    for record in wastage_records:
        print(
            f"Date: {record['date']} | "
            f"Reason: {record['reason']} | "
            f"Wastage: {record['wastage']} litres"
        )
