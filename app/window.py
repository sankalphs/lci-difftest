import tkinter as tk


class Counter:
    def __init__(self, root):
        self.n = 0
        self.root = root
        self.label = tk.Label(root, text="0")
        self.label.pack()

    def click(self):
        self.n += 1
        self.label.config(text=str(self.n))


def main():
    try:
        root = tk.Tk()
    except tk.TclError:
        return cli_mode()
    c = Counter(root)
    c.click()
    root.update()
    text = c.label.cget("text")
    root.destroy()
    return text


def cli_mode():
    return str(counter_total + 1)     # planted bug: no such name, only without a display
