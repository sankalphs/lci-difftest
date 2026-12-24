import tkinter as tk

root = tk.Tk()
label = tk.Label(root, text="Notes")
label.pack()
root.update()
print("DIFF::label=" + label["text"])
root.destroy()
