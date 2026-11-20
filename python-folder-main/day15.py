
from tkinter import*

root = Tk()
root.title("text widget")

def show_text():
    content=text_widget.get("1.0",END)
    print(content)

text_widget = Text(root,height=3,width=30)
text_widget.pack()

Button = Button(root,text="read text",command=show_text)
Button.pack()
root.geometry("300x200")


root.mainloop()


#canvaus tk

from tkinter import*
root = Tk()

root.title("Cancas Example")
Canvas = Canvas(root,width=300, height=200, bg="lightbulb")

Canvas.pack()
Canvas.create_rectangle(50,50,150,100,fill="red")
Canvas.create_oval(50,120,150,180,fill="green")

root.mainloop()

#grid
from tkinter import*
root = Tk()

label1 = Label(root,text="row 0, column 0")
label1.grid(row=0,column=0)

label2 = Label(root,text="row 0, coulmn 1")
label2.grid(row=0,column=1)

root.geometry("300x200")

root.mainloop()