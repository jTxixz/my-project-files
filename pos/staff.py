import tkinter as tk
from tkinter import *
from tkinter import messagebox, ttk
from tkmacosx import Button as macbutton
# import mysql.connector




root = tk.Tk()
root.title("POS System")
root.geometry("800x620")
root.configure(bg="white")
selectedid = None

def connectdb():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="jonathan098",
        database="POS_DB"
    )



def create():
    name = entname.get().strip()
    role = entrole.get().strip()
    if not name or not role:
        messagebox.showwarning("Warning", "Please fill in all fields")
        return
    try:
        con = connectdb()
        cursor = con.cursor()
        cursor.execute(
            "INSERT INTO STAFF (STAFF_NAME, ROLE) VALUES (%s, %s)",
            (name, role)
        )
        con.commit()
        con.close()

        messagebox.showerror("Save","Save Successful")
        loaddata()
        entname.delete(0, END)
        entrole.delete(0, END)
    except Exception as e:
        messagebox.showerror("Error", str(e))


def loaddata():
    try:
        con=connectdb()
        cursor=con.cursor()
        query="SELECT * FROM STAFF ORDER BY STAFF_ID"
        cursor.execute(query)

        rows = cursor.fetchall()

        #to clear old data if it has 
        for item in tree.get_children():
            tree.delete(item)

        for row in rows:
            tree.insert("",tk.END,values=row)

    except Exception as e:
        messagebox.showerror("Error",str(e))

def selectedrow(event):
    global selectedid
    selecteditem = tree.focus()
    data = tree.item(selecteditem, "values")

    if data:
        selectedid = data[0]
        entname.delete(0, END)
        entname.insert(0, data[1])

        entrole.delete(0, END)
        entrole.insert(0, data[2])

        entname.focus()


def update():
    global selectedid
    if selectedid is None:
        messagebox.showwarning("warning", "please click a row first")
        return
    name = entname.get().strip()
    role = entrole.get().strip()
    if not name or not role:
        messagebox.showwarning("Warning", "Please fill in all fields")
        return
    try:
        con = connectdb()
        cursor = con.cursor()
        query = "UPDATE STbarAFF SET STAFF_NAME=%s, ROLE=%s WHERE STAFF_ID=%s"
        cursor.execute(query, (name, role, selectedid))
        con.commit()

        con.close()
        messagebox.showinfo("Update", "Update successful")
        loaddata()
        cleardata()

    except Exception as e:
        messagebox.showerror("Error", str(e))

def cleardata():
    global selectedid
    entname.delete(0, END)
    entrole.delete(0, END)
    selectedid = None
    entname.focus()


def delete():
    global selectedid
    if selectedid is None:
        messagebox.showwarning("warning", "please click a row first")
        return
    try:
        con = connectdb()
        cursor = con.cursor()
        query = "DELETE FROM STAFF WHERE STAFF_ID=%s"
        cursor.execute(query, (selectedid,))
        con.commit()
        con.close()
        messagebox.showinfo("Delete", "Delete successful")

        loaddata()
        cleardata()
    except Exception as e:
        messagebox.showerror("Error", str(e))


Label(root, text="Staff Management", fg="black", bg="white",
font=("Arial", 18, "bold")).pack(pady=20)


f1 = Frame(root, bg="white")
f1.pack()
Label(f1, text="Staff Name:", bg="white", fg="black",
font=("Arial", 11, "bold")).grid(row=0, column=0, padx=10, pady=5, sticky="e")
entname = Entry(f1, width=35, bg="white", fg="black", relief="solid")
entname.grid(row=0, column=1, padx=5, pady=5)

Label(f1, text="Role:", bg="white", fg="black",
font=("Arial", 11, "bold")).grid(row=1, column=0, padx=10, pady=5, sticky="e")
entrole = Entry(f1, width=35, bg="white", fg="black", relief="solid")
entrole.grid(row=1, column=1, padx=5, pady=5)

f2 = Frame(root, bg="white")
f2.pack(pady=15)
macbutton(f2, text="Create",            bg="green",       fg="white", width=100, command=create).grid(row=0, column=0, padx=5)
macbutton(f2, text="Update",            bg="dodgerblue",  fg="white", width=100, command=update).grid(row=0, column=1, padx=5)
macbutton(f2, text="Delete",            bg="red",         fg="white", width=100, command=delete).grid(row=0, column=2, padx=5)
macbutton(f2, text="Back to Dashboard", bg="gray",        fg="white", width=160).grid(row=0, column=3, padx=5)

f3 = Frame(root, bg="white")
f3.pack(fill="x", padx=10, pady=5)

cols = ("ID", "Name", "Role")
tree = ttk.Treeview(f3, columns=cols, show="headings", height=14)
for col in cols:
    tree.heading(col, text=col)
    tree.column("ID",   width=80,  anchor="center")
    tree.column("Name", width=300, anchor="w")
    tree.column("Role", width=300, anchor="w")

tree.bind("<Double-1>",selectedrow)

scrollbar = ttk.Scrollbar(f3, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
tree.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")



loaddata()

root.mainloop()
