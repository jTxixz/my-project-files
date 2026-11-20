#logging 
import tkinter as tk
from tkinter import *
from tkinter import messagebox
from tkmacosx import Button as macbutton
import mysql.connector

root =tk.Tk()
root.title("login form")
root.geometry("500x400")
def connectdb():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="jonathan098",
        database="POS_DB"  
    )
def login():
    username=username_entry.get()
    password=password_entry.get()
    if username == "" or password =="":
        messagebox.showwarning("Warning please fill username and password")
        return 
    try:
        con = connectdb()
        cursor= con.cursor()
        query = "SELECT * FROM USER WHERE USER_NAME=%s AND PASSWORDS=%s"
        cursor.execute(query,(username,password))
        result = cursor.fetchone()

        if result:
            root.withdraw()
            import dashbaord
            
        else:
            messagebox.showinfo("Login","Login Fail")
        con.close()
    except Exception as e:
        messagebox.showerror("Error",str(e))



Label(root, text="POS", fg="white", font=("arial", 12, "bold")).pack(pady=10)

Label(root, text="username").pack()
username_entry = Entry(root, bg="white", fg="black")
username_entry.pack()

Label(root, text="password").pack()
password_entry = Entry(root, show="*", bg="white", fg="black")
password_entry.pack()


msg_label = Label(root, text="")
msg_label.pack()

Button= tk.Frame(root)
Button.pack(pady=10)


macbutton(Button,text="login",width=150,bg="green",height=50, command=login).pack()


root.mainloop()


