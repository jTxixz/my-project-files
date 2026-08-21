import tkinter as tk 
from tkinter import messagebox
#for mac os user 
from tkmacosx import Button as MacButton
#for treeview module ttk import
from tkinter import ttk
import mysql.connector

root=tk.Tk()
root.title("POS System ")
root.geometry("700x500")
selectedid = None

def connectdb():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="jonathan098",
        database="POS_DB"
    )

categories ={}
def loadCATEGORY():
    global categories
    try:
        con=connectdb()
        cursor = con.cursor()
        query="SELECT * FROM CATEGORY"
        cursor.execute(query)
        rows = cursor.fetchall()
        con.close()

        categories = {row[1]: row[0] for row in rows}
        combo["values"]=list(categories.keys())
    except Exception as e:
        messagebox.showerror("Error", str(e))

def selectedcombo(event):
    name=combo.get()
    return ("categroy id:", categories.get(name))


def cleardata():
    global selectedid
    entryitemname.delete(0, tk.END)
    entryprice.delete(0, tk.END)
    entrybarcode.delete(0, tk.END)
    combo.set("Select Category")
    selectedid = None
    entryitemname.focus()

def loadITEMS():
    for item in tree.get_children():
        tree.delete(item)
    try:
        con = connectdb()
        cursor = con.cursor()
        query = """
            SELECT ITEM.ITEM_ID, ITEM.ITEM_NAME, ITEM.PRICE, ITEM.BARCODE, CATEGORY.CAT_NAME 
            FROM ITEM 
            LEFT JOIN CATEGORY ON ITEM.CAT_ID = CATEGORY.CAT_ID
            ORDER BY ITEM.ITEM_ID
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        for row in rows:
            tree.insert("", tk.END, values=row)
        con.close()
    except Exception as e:
        messagebox.showerror("Error", str(e))


def selectedrow(event):
    global selectedid
    selecteditem = tree.focus()
    data = tree.item(selecteditem, "values")

    if not data:
        return

    selectedid = data[0]
    entryitemname.delete(0, tk.END)
    entryitemname.insert(0, data[1])

    entryprice.delete(0, tk.END)
    entryprice.insert(0, data[2])

    entrybarcode.delete(0, tk.END)
    entrybarcode.insert(0, data[3])

    category_name = data[4] if len(data) > 4 else ""
    combo.set(category_name if category_name else "Select Category")
    entryitemname.focus()

def save():
    itemname=entryitemname.get().strip()
    price=entryprice.get().strip()
    barcode=entrybarcode.get().strip()

    if itemname == "" or price == "" or barcode == "":
        messagebox.showwarning("Warning", "Please fill item information")
        return
    
    selected_name = combo.get()
    if selected_name not in categories:
        messagebox.showwarning("Warning", "Please select a valid category")
        return
    
    catid = categories[selected_name]

    try:
        con = connectdb()
        cursor = con.cursor()
        query = "INSERT INTO ITEM(ITEM_NAME,PRICE,BARCODE,CAT_ID) VALUES(%s,%s,%s,%s)"
        cursor.execute(query, (itemname, price, barcode, catid))
        con.commit()
        con.close()
        messagebox.showinfo("Save", "Save successful")
        loadCATEGORY()
        loadITEMS()
        cleardata()
    except Exception as e:
        messagebox.showerror("Error", str(e))


def update():
    global selectedid
    if selectedid is None:
        messagebox.showwarning("Warning", "Please click a row first")
        return

    itemname = entryitemname.get().strip()
    barcode = entrybarcode.get().strip()
    price = entryprice.get().strip()
    selected_name = combo.get()

    if not itemname or not barcode or not price:
        messagebox.showwarning("Warning", "Please fill in all fields")
        return

    if selected_name not in categories:
        messagebox.showwarning("Warning", "Please select a valid category")
        return

    catid = categories[selected_name]

    try:
        con = connectdb()
        cursor = con.cursor()
        query = """
            UPDATE ITEM
            SET ITEM_NAME=%s, BARCODE=%s, PRICE=%s, CAT_ID=%s
            WHERE ITEM_ID=%s
        """
        cursor.execute(query, (itemname, barcode, price, catid, selectedid))
        con.commit()
        con.close()
        messagebox.showinfo("Update", "Update successful")
        loadCATEGORY()
        loadITEMS()
        cleardata()
    except Exception as e:
        messagebox.showerror("Error", str(e))


def delete():
    global selectedid
    if selectedid is None:
        messagebox.showwarning("Warning", "Please click a row first")
        return

    try:
        con = connectdb()
        cursor = con.cursor()
        query = "DELETE FROM ITEM WHERE ITEM_ID=%s"
        cursor.execute(query, (selectedid,))
        con.commit()
        con.close()

        messagebox.showinfo("Delete", "Delete successful")
        loadITEMS()
        cleardata()
    except Exception as e:
        messagebox.showerror("Error", str(e))



tk.Label(root,text="My Item Database List",font=("Arial",20,"bold"),pady=20).pack()

input_frame = tk.Frame(root)
input_frame.pack(pady=10)

lblitemname=tk.Label(input_frame,text="Item Name")
lblitemname.grid(row=0,column=0,pady=5,padx=20,sticky='w')

entryitemname=tk.Entry(input_frame,bg="white", fg="black", insertbackground="black")
entryitemname.grid(row=0,column=1,pady=5,padx=10)

lblprice=tk.Label(input_frame,text="Price")
lblprice.grid(row=0,column=2,pady=5,padx=20,sticky='w')

entryprice=tk.Entry(input_frame,bg="white", fg="black", insertbackground="black")
entryprice.grid(row=0,column=3,pady=5,padx=10)

lblbarcode=tk.Label(input_frame,text="Barcode")
lblbarcode.grid(row=1,column=0,pady=5,padx=20,sticky='w')

entrybarcode=tk.Entry(input_frame,bg="white", fg="black", insertbackground="black")
entrybarcode.grid(row=1,column=1,pady=5,padx=10)

lblcategory=tk.Label(input_frame,text="Category")
lblcategory.grid(row=1,column=2,pady=5,padx=20,sticky='w')

combo=ttk.Combobox(input_frame,values=[""])
combo.grid(row=1,column=3,pady=5,padx=10)
combo.set("Select Category")

#input_frame = tk.Frame(root)
#input_frame.pack(pady=10)

btncreate=MacButton(input_frame,text="Create",width=120,bg="white",height=30,command=save)
btncreate.grid(row=2,column=0,pady=5,padx=5,sticky='w')

btncreate=MacButton(input_frame,text="Update", width=120, bg="white",height=30,command=update)
btncreate.grid(row=2,column=1,pady=5,padx=5,sticky="w")

btncreate=MacButton(input_frame,text="Delete", width=120, bg="white",height=30,command=delete)
btncreate.grid(row=2,column=2,pady=5,padx=5,sticky="w")

btncreate=MacButton(input_frame,text="Back to dashboard", width=120, bg="white",height=30)
btncreate.grid(row=2,column=3,pady=5,padx=5,sticky="w")

combo.bind("<<ComboboxSelected>>",selectedcombo)

# Display Frame for Treeview
tree_frame = tk.Frame(root)
tree_frame.pack(pady=20, fill='both', expand=True, padx=20)

tree = ttk.Treeview(tree_frame, columns=("ID", "Name", "Price", "Barcode", "Category"), show="headings")
tree.heading("ID", text="ID")
tree.heading("Name", text="Item Name")
tree.heading("Price", text="Price")
tree.heading("Barcode", text="Barcode")
tree.heading("Category", text="Category")

tree.column("ID", width=50, anchor="center")
tree.column("Name", width=150)
tree.column("Price", width=80)
tree.column("Barcode", width=120)
tree.column("Category", width=120)

tree.pack(side="left", fill='both', expand=True)

scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")



tree.bind("<Double-1>",selectedrow)


loadCATEGORY()
loadITEMS()


root.mainloop()
