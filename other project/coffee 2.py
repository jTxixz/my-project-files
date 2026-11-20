# Simple Coffee App

menu = {
    "espresso": 1.5,
    "latte": 3.5,
    "cappuccino": 3.0
}

balance = 0.0

print("☕ Welcome to the Coffee App ☕")

while True:
    print("\nMenu:")
    for drink, price in menu.items():
        print(f"- {drink.title()} : ${price}")

    print("\nOptions:")
    print("1. Order coffee")
    print("2. Add money")
    print("3. Check balance")
    print("4. Exit")

    choice = input("Choose an option (1-4): ")

    if choice == "1":
        order = input("Enter coffee name: ").lower()
        if order in menu:
            if balance >= menu[order]:
                balance -= menu[order]
                print(f"✅ Here is your {order}. Enjoy!")
            else:
                print("❌ Not enough balance. Please add money.")
        else:
            print("❌ Coffee not found.")

    elif choice == "2":
        try:
            amount = float(input("Enter amount to add: $"))
            if amount > 0:
                balance += amount
                print(f"💰 Balance updated: ${balance}")
            else:
                print("❌ Enter a valid amount.")
        except ValueError:
            print("❌ Invalid input.")

    elif choice == "3":
        print(f"💳 Current balance: ${balance}")

    elif choice == "4":
        print("👋 Thank you for using the Coffee App!")
        break

    else:
        print("❌ Invalid option. Try again.")
        #End Coffee App
        break
    
# Advanced Coffee App

menu = {
    "espresso": 1.5,
    "latte": 3.5,
    "cappuccino": 3.0
}

stock = {
    "espresso": 5,
    "latte": 5,
    "cappuccino": 5
}

order_history = []
balance = 0.0
points = 0

print("☕ Welcome to the Coffee App ☕")

while True:
    print("\nMenu:")
    for drink, price in menu.items():
        print(f"- {drink.title()} : ${price} (Stock: {stock[drink]})")

    print("\nOptions:")
    print("1. Order coffee")
    print("2. Add money")
    print("3. Check balance")
    print("4. View order history")
    print("5. Exit")

    choice = input("Choose an option (1-5): ")

    if choice == "1":
        order = input("Enter coffee name: ").lower()

        if order in menu:
            if stock[order] <= 0:
                print("❌ Out of stock.")
                continue

            print("Choose size: small / medium / large")
            size = input("Enter size: ").lower()

            size_extra = 0
            if size == "medium":
                size_extra = 0.5
            elif size == "large":
                size_extra = 1
            elif size != "small":
                print("❌ Invalid size.")
                continue

            price = menu[order] + size_extra

            # Free coffee with points
            if points >= 10:
                print("🎉 You have 10 points! Free coffee!")
                points -= 10
                stock[order] -= 1
                order_history.append(f"{size.title()} {order.title()} (FREE)")
                continue

            if balance >= price:
                balance -= price
                stock[order] -= 1
                points += int(price)
                order_history.append(f"{size.title()} {order.title()} - ${price}")
                print(f"✅ Here is your {size} {order}. Enjoy!")
                print(f"⭐ Points: {points}")
            else:
                print("❌ Not enough balance. Please add money.")
        else:
            print("❌ Coffee not found.")

    elif choice == "2":
        try:
            amount = float(input("Enter amount to add: $"))
            if amount > 0:
                balance += amount
                print(f"💰 Balance updated: ${balance}")
            else:
                print("❌ Enter a valid amount.")
        except ValueError:
            print("❌ Invalid input.")

    elif choice == "3":
        print(f"💳 Current balance: ${balance}")
        print(f"⭐ Points: {points}")

    elif choice == "4":
        print("\n📜 Order History:")
        if order_history:
            for item in order_history:
                print(f"- {item}")
        else:
            print("No orders yet.")

    elif choice == "5":
        print("👋 Thank you for using the Coffee App!")
        break

    else:
        print("❌ Invalid option. Try again.")