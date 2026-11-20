import tkinter as tk
from tkinter import *
from tkinter import messagebox

import mysql.connector
from tkmacosx import Button as macbutton


selectedid = None


def connectdb():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="jonathan098",
        database="POS_DB"
    )


def loaddata():
    try:
        con = connectdb()
        cursor = con.cursor()
        cursor.execute("SELECT * FROM CATEGORY ORDER BY CAT_ID")
        rows = cursor.fetchall()
        con.close()

        lst.delete(0, END)
        for row in rows:
            lst.insert(END, f"{row[0]:<20}{row[1]}")
    except Exception as e:
        messagebox.showerror("Error", str(e))


def cleardata():
    global selectedid
    entry.delete(0, END)
    lst.selection_clear(0, END)
    selectedid=None
    entry.focus()


def selectedrow(event):
    global selectedid
    selected_index = lst.curselection()
    if not selected_index:
        return

    selected_text = lst.get(selected_index[0])
    selectedid = selected_text[:20].strip()
    name = selected_text[20:].strip()

    entry.delete(0, END)
    entry.insert(0, name)
    entry.focus()


def create():
    name = entry.get().strip()
    if not name:
        messagebox.showwarning("Warning", "Please enter a category name")
        return

    try:
        con = connectdb()
        cursor = con.cursor()
        cursor.execute("INSERT INTO CATEGORY (CAT_NAME) VALUES (%s)", (name,))
        con.commit()
        con.close()

        messagebox.showinfo("Save", "Category saved successfully")
        loaddata()
        cleardata()
    except Exception as e:
        messagebox.showerror("Error", str(e))


def update():
    global selectedid
    if selectedid is None:
        messagebox.showwarning("Warning", "Please select a category first")
        return

    name = entry.get().strip()
    if not name:
        messagebox.showwarning("Warning", "Please enter a category name")
        return

    try:
        con = connectdb()
        cursor = con.cursor()
        cursor.execute(
            "UPDATE CATEGORY SET CAT_NAME=%s WHERE CAT_ID=%s",
            (name, selectedid)
        )
        con.commit()
        con.close()

        messagebox.showinfo("Update", "Category updated successfully")
        loaddata()
        cleardata()
    except Exception as e:
        messagebox.showerror("Error", str(e))

root = tk.Tk()
root.title("POS System")
root.geometry("800x620")
root.configure(bg="white")

Label(root, text="Category Management", fg="black", bg="white", font=("Arial", 18, "bold")).pack(pady=20)

f1 = Frame(root, bg="white")
f1.pack()

Label(f1, text="Category Name:", bg="white", fg="black").grid(row=0, column=0, padx=10)
entry = Entry(f1, width=35, bg="white", fg="black")
entry.grid(row=0, column=1, padx=5)

f2 = Frame(root, bg="white")
f2.pack(pady=15)

macbutton(f2, text="Create", bg="green", fg="white", width=100, command=create).grid(row=0, column=0, padx=5)
macbutton(f2, text="Update", bg="dodgerblue", fg="white", width=100, command=update).grid(row=0, column=1, padx=5)
macbutton(f2, text="Delete", bg="red", fg="white", width=100).grid(row=0, column=2, padx=5)

f3 = Frame(root, bg="white")
f3.pack(fill="x", padx=10)

Label(f3, text=f"{'ID':<20}{'Name'}", font=("Courier", 12, "bold"), bg="lightgray", anchor="w").pack(fill="x")

lst = Listbox(root, font=("Courier", 12), bg="white", fg="black", width=80, height=16, borderwidth=0, highlightthickness=1)
lst.pack(padx=10, pady=2, fill="x")
lst.bind("<<ListboxSelect>>", selectedrow)

f4 = Frame(root, bg="white")
f4.pack(pady=15)

macbutton(f4, text="Refresh", bg="lightgray", fg="black", width=140, command=loaddata).grid(row=0, column=0, padx=10)
macbutton(f4, text="Back to Dashboard", bg="gray", fg="white", width=180, command=root.destroy).grid(row=0, column=1, padx=10)

loaddata()

root.mainloop()
