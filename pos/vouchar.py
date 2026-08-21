import tkinter as tk
from tkinter import *
from tkinter import ttk
from tkmacosx import Button as macbtton
import mysql.connector
from tkinter import messagebox

root= tk.Tk()

root.title("POS System") 
root.geometry("800x600")

def connectdb():
    return mysql.connector.connect(
        host = "localhost",
        user = "root",
        password = "jonathan098",
        database = "POS_DB"
        )
        
def loaddata():
    staff_names = []
    try:
        con = connectdb()
        cursor = con.cursor()
        query = "SELECT STAFF_NAME FROM STAFF ORDER BY STAFF_NAME"
        cursor.execute(query)
        rows = cursor.fetchall()
        con.close()

        staff_names = [row[0] for row in rows]
    except Exception as e:
        messagebox.showerror("Error", str(e))
    return staff_names



    
def loadITEMS():
        
    try:
        con = connectdb()
        cursor = con.cursor()
        query = "SELECT item_id,item_name, price, barcode FROM ITEM;"
        cursor.execute(query)
        rows = cursor.fetchall()
        con.close()

        for item in items_tree.get_children():
            items_tree.delete(item)
        for row in rows:
            items_tree.insert("", END, values=row)
    except Exception as e:
        messagebox.showerror("Error", str(e))

def add_by_code():
    code = barcode_entry.get().strip()
    for item in items_tree.get_children():
        values = items_tree.item(item, "values")
        items_id= values[3]
        price = float(values[2])
        name = values[1]

        if items_id == code:
            qty =1 
            total = price * qty
            cart_tree.insert("", "end", values=(name,price,qty,total))
            return
    
    messagebox.showinfo("Item Info", "item not found")

def check_select():
    selected=cart_tree.selection()

    if not selected:
        messagebox.showinfo("Selected","please select in card view")
        return
    itemname = selected[0]
    values = cart_tree.item(itemname,"values")

    price = float(values[1])
    qty = int(values[2])
    total = float(values[3])
    qty += 1
    total = price * qty
    cart_tree.item(itemname,values=(itemname,price,qty,total))


def select():
    selected=cart_tree.selection()

    if not selected:
        messagebox.showinfo("Selected","please select in card view")
        return
    itemname = selected[0]
    values = cart_tree.item(itemname,"values")

    price = float(values[1])
    qty = int(values[2])
    total = float(values[3])
    qty -= 1
    total = price - qty
    cart_tree.item(itemname,values=(itemname,price,qty,total))

def remove_item():
    selected = cart_tree.selection()
    if not selected:
        messagebox.showinfo("Selected", "Please select an item in cart view")
        return

    cart_tree.delete(selected[0])
    messagebox.showinfo("Success", "Item removed successfully")

def clear_cart():
    items = cart_tree.get_children()
    if not items:
        messagebox.showinfo("Cart", "Cart is already empty")
        return

    for item in items:
        cart_tree.delete(item)

    messagebox.showinfo("Success", "Cart cleared successfully")

staff_names = loaddata()
bg_color = "black"
main_frame = tk.Frame(root, bg="white")
main_frame.pack(fill=BOTH, expand=True, padx=2, pady=2)
        
title_label = Label(main_frame, text="POS Sales", font=("Arial", 22, "bold"), bg=bg_color)
title_label.pack(pady=15)
        
content_frame = tk.Frame(main_frame, bg="white")
content_frame.pack(fill=BOTH, expand=True, padx=20)
        
left_frame = Frame(content_frame, bg="white")
left_frame.place(relx=0, rely=0, relwidth=0.48, relheight=0.9)
        
right_frame = Frame(content_frame, bg="white")
right_frame.place(relx=0.52, rely=0, relwidth=0.48, relheight=0.9)
        
barcode_lbl = Label(left_frame, text="Barcode Search:", font=("Arial", 12, "bold"), bg="black")
barcode_lbl.pack(anchor=W)
        
search_frame = Frame(left_frame, bg=bg_color)
search_frame.pack(fill=X, pady=(2, 10))
        
barcode_entry = Entry(search_frame, font=("Arial", 12))
barcode_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))
        
search_btn = Button(search_frame, text="Search",command=add_by_code)
search_btn.pack(side=RIGHT)
        
items_lbl = Label(left_frame, text="Items:", font=("Arial", 12, "bold"), bg=bg_color)
items_lbl.pack(anchor=W)
        
columns_items = ("ID","Name", "Price", "Barcode")
items_tree = ttk.Treeview(left_frame, columns=columns_items, show="headings")
for col in columns_items:
    items_tree.heading(col, text=col)

items_tree.column("ID", width=20, anchor=W)
items_tree.column("Name", width=50, anchor=W)
items_tree.column("Price", width=80, anchor=E)
items_tree.column("Barcode", width=80, anchor=E)
items_tree.pack(fill=BOTH, expand=True, pady=(2, 0))

cart_lbl = Label(right_frame, text="Cart:", font=("Arial", 12, "bold"), bg=bg_color)
cart_lbl.pack(anchor=W)

columns_cart = ("Name", "Price", "Qty", "Total")
cart_tree = ttk.Treeview(right_frame, columns=columns_cart, show="headings")
for col in columns_cart:
    cart_tree.heading(col, text=col)

cart_tree.column("Name", width=100, anchor=W)
cart_tree.column("Price", width=60, anchor=E)
cart_tree.column("Qty", width=40, anchor=CENTER)
cart_tree.column("Total", width=70, anchor=E)
cart_tree.pack(fill=BOTH, expand=True, pady=(2, 10))

cart_btn_frame = Frame(right_frame, bg="white")
cart_btn_frame.pack(fill=X, pady=(0, 10))

add_qty_btn = Button(cart_btn_frame, text="+ Qty",command=check_select)
add_qty_btn.pack(side=LEFT, expand=True, fill=X)

sub_qty_btn = Button(cart_btn_frame, text="- Qty",command=select)
sub_qty_btn.pack(side=LEFT, expand=True, fill=X)

remove_btn = Button(cart_btn_frame, text="Remove",command=remove_item)
remove_btn.pack(side=LEFT, expand=True, fill=X)

clear_btn = Button(cart_btn_frame, text="Clear Cart",command=clear_cart)
clear_btn.pack(side=LEFT, expand=True, fill=X)

total_frame = Frame(right_frame, bg="white")
total_frame.pack(fill=X, pady=(5, 5))

total_lbl = Label(total_frame, text="Total:", font=("Arial", 12, "bold"), bg="white",fg="black")
total_lbl.pack(side=LEFT)

total_val = Label(total_frame, text="0.00", font=("Arial", 12, "bold"), fg="green", bg="white")
total_val.pack(side=RIGHT)

staff_lbl = Label(right_frame, text="Staff Name:", font=("Arial", 12, "bold"), bg="white", fg="black")
staff_lbl.pack(anchor=W)

staff_combo = ttk.Combobox(right_frame, state="readonly")
staff_combo["values"] = staff_names
if staff_names:
    staff_combo.current(0)
staff_combo.pack(fill=X, pady=(2, 10))

action_btn_frame = Frame(right_frame, bg="white")
action_btn_frame.pack(fill=X, pady=(0, 5))

checkout_btn = macbtton(action_btn_frame, text="Checkout", bg="#32a852", fg="white", font=("Arial", 12, "bold"), borderless=1)
checkout_btn.pack(side=LEFT, expand=True, fill=X, padx=(0, 2), ipady=5)

print_btn = macbtton(action_btn_frame, text="Print Receipt", bg="#2a75d3", fg="white", font=("Arial", 12, "bold"), borderless=1)
print_btn.pack(side=LEFT, expand=True, fill=X, padx=(2, 0), ipady=5)

back_btn = macbtton(main_frame, text="Back to Dashboard")
back_btn.pack(side=BOTTOM, pady=20)

loadITEMS()

root.mainloop()




