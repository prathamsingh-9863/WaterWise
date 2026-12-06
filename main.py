from datetime import datetime
import usage as usage_module
import targets as targets_module
import wastage as wastage_module
import suggestions as suggestions_module



usage_records = []
wastage_records = []
daily_target = 0

def save_record(record):
    usage_module.save_record(record)
        

def load_records():
    usage_module.load_records(usage_records)


def load_wastage():
    wastage_module.load_wastage(wastage_records)


def load_target():
    global daily_target
    daily_target = targets_module.load_target()

        

def add_usage():
    usage_module.add_usage(usage_records)



def save_target():
    targets_module.save_target(daily_target)



def view_usage():
    usage_module.view_usage(usage_records)


def calculate_total():
    return usage_module.calculate_total(usage_records)

    
def analyze_usage():
    return usage_module.analyze_usage(usage_records)

    
def set_target():
    global daily_target

    print()
    print("========== SET DAILY TARGET ==========")

    try:
        target = float(input("Enter daily water usage target in litres: "))
    except ValueError:
        print("Invalid target. Please enter a number.")
        return

    if target <= 0:
        print("Target must be greater than 0.")
        return

    daily_target = target
    save_target()

    print()
    print("Daily water usage target set successfully!")
    print("Target:", daily_target, "Litres per day")   


def check_target():
    return targets_module.check_target(daily_target, usage_records)

 
def track_wastage():
    wastage_module.track_wastage(wastage_records)

    

def save_wastage(record):
    wastage_module.save_wastage(record)


def view_wastage():
    wastage_module.view_wastage(wastage_records)


def water_saving_suggestions():
    suggestions_module.water_saving_suggestions(
        usage_records, wastage_records
    )

            
def show_menu():
    print("\n--- WaterWise - Water Usage Monitor ---")
    print("1. Add Water Usage")
    print("2. View Water Usage")
    print("3. Calculate Total Usage")
    print("4. Water Usage Analysis")
    print("5. Set Daily Target")
    print("6. Check Target Status")
    print("7. Track Water Wastage")
    print("8. View Water Wastage")
    print("9. Water Saving Suggestions")
    print("10. Exit")

def run_console():
    
    

    while True:

        show_menu()

        try:
            choice = int(input("Enter your choice: "))
        except:
            print("Invalid input. Please enter a number.")
            continue

        if choice == 1:
            add_usage()

        elif choice == 2:
            view_usage()

        elif choice == 3:
            total = calculate_total()
            print()
            print("========== TOTAL WATER USAGE ==========")

            if len(usage_records) == 0:
                print("No water usage records found.")
            else:
                print("Total Water Usage:", total, "Litres")

        elif choice == 4:
            category_totals, highest_category, highest_usage = analyze_usage()

            print()
            print("========== WATER USAGE ANALYSIS ==========")

            if len(usage_records) == 0:
                print("No water usage records found.")
            else:
                for category in category_totals:
                    print(category, ":", category_totals[category], "Litres")

                print()
                print("Highest Usage Category:", highest_category)
                print("Usage:", highest_usage, "Litres")

        elif choice == 5:
            set_target()

        elif choice == 6:
            today_total, difference, status = check_target()

            print()
            print("========== TARGET STATUS ==========")

            if status == "Target not set":
                print(status)
            else:
                print("Today's Usage:", today_total, "Litres")
                print("Daily Target:", daily_target, "Litres")
                print("Status:", status)

                if status == "Within Target":
                    print("Remaining:", difference, "Litres")
                else:
                    print("Excess:", difference, "Litres")

        elif choice == 7:
            track_wastage()

        elif choice == 8:
            view_wastage()

        elif choice == 9:
            water_saving_suggestions()

        elif choice == 10:
            print()
            print("Thank you for using WaterWise!")
            break

        else:
            print("Invalid choice. Please select a number from 1 to 10.")
 

load_records()
load_wastage()
load_target()
                
if __name__ == "__main__":
    run_console()
