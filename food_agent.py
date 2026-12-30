# Chalane ka tareeqa:
#   1) pip install anthropic
#   2) API key set karein:
#        Windows (PowerShell):  $env:ANTHROPIC_API_KEY="apni-key"
#        Mac/Linux:             export ANTHROPIC_API_KEY="apni-key"
#   3) python food_agent.py
import json
import sqlite3

import anthropic

MENU = {
    "Zinger Burger": 450, "Chicken Patty Burger": 300, "Beef Smash Burger": 650,
    "Double Zinger": 700, "Grilled Chicken Burger": 550,
    **{f"{p} Pizza {s}": r for p in ("Chicken Tikka", "Fajita", "Pepperoni")
       for s, r in (("S", 600), ("M", 1100), ("L", 1600))},
    "Veggie Pizza S": 550, "Veggie Pizza M": 1000, "Veggie Pizza L": 1450,
    "Chicken Biryani": 350, "Beef Biryani": 420, "Chicken Pulao": 330, "Egg Fried Rice": 380,
    "Chicken Karahi Half": 1100, "Chicken Karahi Full": 2000,
    "Mutton Karahi Half": 2000, "Mutton Karahi Full": 3800,
    "Chicken Handi Half": 1200, "Chicken Handi Full": 2200,
    "Chicken Tikka": 400, "Seekh Kabab (4)": 600, "Malai Boti": 650, "Beef Bihari": 700,
    "Chicken Shawarma": 250, "Zinger Shawarma": 350, "Paratha Roll": 300, "Mayo Garlic Roll": 320,
    "Chicken Manchurian": 750, "Chowmein": 550, "Hot & Sour Soup": 300,
    "Fries": 250, "Loaded Fries": 500, "Nuggets (6)": 350, "Raita": 80, "Naan": 40, "Roghni Naan": 80,
    "Kheer": 200, "Gulab Jamun (4)": 220, "Brownie": 300,
    "Soft Drink": 100, "Water": 70, "Mint Margarita": 250, "Lassi": 200,
    "Solo Deal (Zinger + Fries + Drink)": 700,
    "Family Deal (L Pizza + 4 Drinks + Loaded Fries)": 2300,
}

cart = {}
db = sqlite3.connect("orders.db")
db.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, items TEXT, "
           "total INTEGER, address TEXT, phone TEXT, time TEXT DEFAULT CURRENT_TIMESTAMP)")


def total():
    return sum(MENU[item] * qty for item, qty in cart.items())


def set_item(item, qty):
    if item not in MENU:
        return "Yeh item menu mein nahi hai."
    if not 0 <= qty <= 50:
        return "Quantity 0 se 50 tak honi chahiye."
    if qty:
        cart[item] = qty
    else:
        cart.pop(item, None)
    return json.dumps({"cart": cart, "total": total()})


def place_order(address, phone):
    if not cart:
        return "Cart khali hai."
    if not address.strip() or not phone.strip():
        return "Address aur phone zaroori hain."
    with db:
        cur = db.execute("INSERT INTO orders (items, total, address, phone) VALUES (?,?,?,?)",
                         (json.dumps(cart), total(), address, phone))
    result = f"Order #{cur.lastrowid} save ho gaya. Total Rs {total()}, cash on delivery."
    cart.clear()
    return result


TOOLS = [
    {"name": "set_item", "description": "Set quantity of a menu item in the cart. 0 removes it.",
     "input_schema": {"type": "object",
                      "properties": {"item": {"type": "string"}, "qty": {"type": "integer"}},
                      "required": ["item", "qty"]}},
    {"name": "place_order",
     "description": "Save the order. Call only after the customer confirms items, total, address and phone.",
     "input_schema": {"type": "object",
                      "properties": {"address": {"type": "string"}, "phone": {"type": "string"}},
                      "required": ["address", "phone"]}},
]
FUNCTIONS = {"set_item": set_item, "place_order": place_order}

SYSTEM = ("You are a food order agent. Reply briefly in the customer's language (Roman Urdu by default). "
          "Sell only from this menu (prices in PKR): " + json.dumps(MENU) +
          " Use set_item for every cart change. Ask if the item or size is unclear. "
          "Before place_order, repeat items, total, address and phone, and wait for a yes.")


def main():
    client = anthropic.Anthropic()
    messages = []
    print("Agent: Assalam o alaikum! Kya khana pasand karenge? (band karne ke liye 'exit')")
    while True:
        text = input("Aap: ").strip()
        if text.lower() == "exit":
            break
        if not text:
            continue
        messages.append({"role": "user", "content": text})
        while True:
            reply = client.messages.create(model="claude-sonnet-5-6", max_tokens=2000,
                                           system=SYSTEM, tools=TOOLS, messages=messages)
            messages.append({"role": "assistant", "content": reply.content})
            for block in reply.content:
                if block.type == "text":
                    print("Agent:", block.text)
            if reply.stop_reason != "tool_use":
                break
            results = [{"type": "tool_result", "tool_use_id": b.id,
                        "content": FUNCTIONS[b.name](**b.input)}
                       for b in reply.content if b.type == "tool_use"]
            messages.append({"role": "user", "content": results})


if __name__ == "__main__":
    main()
