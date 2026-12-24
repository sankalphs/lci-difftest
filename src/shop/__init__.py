import os
import sqlite3

from flask import Flask, render_template


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config["DATABASE"] = os.path.join(app.instance_path, "shop.db")

    @app.get("/")
    def index():
        return render_template("index.html", title=os.environ.get("SHOP_TITLE", "Shop"))

    @app.get("/items")
    def items():
        # planted bug: nobody creates the instance folder (it is in .gitignore)
        db = sqlite3.connect(app.config["DATABASE"])
        db.execute("create table if not exists item (name text)")
        return {"n": db.execute("select count(*) from item").fetchone()[0]}

    return app
