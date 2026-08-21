from tkinter import*

root=Tk()
root.title("POS System")
root.geometry("500x400")

root.columnconfigure(0, weight=1)
root.columnconfigure(1, weight=1)

Label1=Label(root,text="POS System Dashboard",fg="white",font=("Normal", 20, "bold"))
Label1.grid(row=0, columnspan=2, pady=15)



def staff():
    root.withdraw()
    import staff

Button1=Button(root,text="    POS Sales    ", bg="green" , fg="black" ,font=("Normal", 15))
Button1.grid(row=1, columnspan=2, pady=15)

text1=Label(root, text="Management", fg="white",font=("Normal", 15, "bold"))
text1.grid(row=2, columnspan=2, pady=15)

Button2=Button(root,text="Category CRUD", font=("Normal", 12))
Button2.grid(row=3, column=0, columnspan=1, padx=5,sticky="e")

Button3=Button(root,text="  Item CRUD  ", font=("Normal", 12))
Button3.grid(row=3, column=1, columnspan=1, padx=5,sticky="w")

Button4=Button(root,text="    Stuff CRUD    ", font=("Normal", 12),command=staff)
Button4.grid(row=4, column=0, columnspan=1, padx=5,sticky="e")

Button5=Button(root,text="     Sales List    ", font=("Normal", 12))
Button5.grid(row=4, column=1, columnspan=1, padx=5, pady=20,sticky="w")

Button5=Button(root,text="   Logout   ", bg="red", fg="black", font=("Normal", 15))
Button5.grid(row=5, columnspan=2, pady=15)

root.mainloop()