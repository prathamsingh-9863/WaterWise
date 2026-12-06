
def water_saving_suggestions(usage_records, wastage_records):
    print("\n--- Water Saving Suggestions ---")

    if usage_records:
        category_totals = {}

        for record in usage_records:
            category = record["category"]
            category_totals[category] = (
                category_totals.get(category, 0) + record["usage"]
            )

        highest_category = max(category_totals, key=category_totals.get)

        suggestions = {
            "Bathing": "Use a bucket instead of a long shower.",
            "Kitchen": "Turn off the tap while washing utensils.",
            "Laundry": "Run the washing machine with full loads.",
            "Toilet": "Check for leaks and avoid unnecessary flushing.",
            "Gardening": "Water plants during cooler hours.",
            "Cleaning": "Use a bucket instead of running water.",
            "Other": "Review your water usage to find ways to reduce it."
        }

        print(f"Highest usage category: {highest_category}")
        print(suggestions.get(
            highest_category,
            "Try to reduce unnecessary water consumption."
        ))
    else:
        print("Add water usage records to receive category-based suggestions.")

    if wastage_records:
        print("\nYou have recorded water wastage.")
        print("Check taps and pipes regularly to prevent leaks.")
        print("Turn off taps when they are not in use.")
