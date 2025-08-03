# run.py - The main entry point for the application
from login import Login
from tkinter import Tk

def main():
    root = Tk()
    app = Login(root)
    root.mainloop()

if __name__ == "__main__":
    main()