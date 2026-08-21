from tkinter import*
def greet():
    Label.config(text="Hello Yha")
root = Tk()
root.title("YHA Lesson")
Label = Label(root,text="welcome")
Label.pack(pady=5)
Button = Button(root,text="click me",command=greet)
Button.pack(pady=5)
root.geometry("400x300")
root.mainloop() 