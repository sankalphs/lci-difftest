import json, os, sys

HOME = os.path.expanduser("~/.config")


def login(token):
    os.makedirs(HOME + "/nw-notes", exist_ok=True)
    json.dump({"token": token}, open(HOME + "/nw-notes/login.json", "w"))


def whoami():
    try:
        print("DIFF::who=" + json.load(open(HOME + "/nw-notes/login.json"))["token"])
    except FileNotFoundError:
        sys.exit("not logged in")


login(sys.argv[3]) if sys.argv[1] == "login" else whoami()
