from tkinter import *
from tkmacosx import Button as macbutton
from tkinter import ttk

root = Tk()
root.title("POS System")
root.geometry("600x400")
root.configure(bg="white")


title = Label(root, text="Safe Transaction Report", bg="white", fg="black",
font=("Arial", 14, "bold"))
title.pack(pady=10)


top_frame = Frame(root, bg="white")
top_frame.pack(pady=5)

Label(top_frame, text="Search by Date:", bg="white", fg="black").grid(row=0, column=0, padx=5)

date_entry = Entry(top_frame, bg="white", fg="black")
date_entry.insert(0, "2025-11-20")
date_entry.grid(row=0, column=1, padx=5)

macbutton(top_frame, text="Search", bg="orange", fg="white").grid(row=0, column=2, padx=5)
macbutton(top_frame, text="Clear", bg="gray", fg="white").grid(row=0, column=3, padx=5)


columns = ("ID", "Amount", "Type", "Date", "Staff")
tree = ttk.Treeview(root, columns=columns, show="headings", height=8)
tree.pack(pady=10, fill="x", padx=20)

for col in columns:
    tree.heading(col, text=col)
    tree.column(col, anchor=CENTER)


tree.insert("", "end", values=("1", "15000.00", "Payment", "2025-11-18 10:25:53", "Staff 1"))


bottom_frame = Frame(root, bg="white")
bottom_frame.pack(pady=10)

macbutton(bottom_frame, text="Refresh", bg="green", fg="white").grid(row=0, column=0, padx=5)
macbutton(bottom_frame, text="Print Receipt", bg="blue", fg="white").grid(row=0, column=1, padx=5)
macbutton(bottom_frame, text="Back to Dashboard", bg="gray", fg="white").grid(row=0, column=2, padx=5)

root.mainloop()