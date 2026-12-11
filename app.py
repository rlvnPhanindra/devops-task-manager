
import os
import sqlite3

from flask import Flask, g, redirect, render_template, request, url_for


app = Flask(__name__)


app.config["DATABASE"] = os.environ.get(
    "DATABASE_PATH",
    os.path.join(app.instance_path, "tasks.sqlite3")
)


def get_db():
    if "db" not in g:
        database_path = app.config["DATABASE"]
        os.makedirs(os.path.dirname(database_path), exist_ok=True)

        g.db = sqlite3.connect(database_path)
        g.db.row_factory = sqlite3.Row

    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0
        )
    """)
    db.commit()


@app.get("/")
def home():
    tasks = get_db().execute(
        "SELECT id, name, completed FROM tasks ORDER BY id"
    ).fetchall()

    return render_template("index.html", tasks=tasks)


@app.post("/add")
def add_task():
    task_name = request.form.get("task", "").strip()

    if task_name:
        db = get_db()
        db.execute(
            "INSERT INTO tasks (name) VALUES (?)",
            (task_name,)
        )
        db.commit()

    return redirect(url_for("home"))


@app.post("/complete/<int:task_id>")
def complete_task(task_id):
    db = get_db()
    db.execute(
        "UPDATE tasks SET completed = 1 WHERE id = ?",
        (task_id,)
    )
    db.commit()

    return redirect(url_for("home"))


@app.post("/delete/<int:task_id>")
def delete_task(task_id):
    db = get_db()
    db.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )
    db.commit()

    return redirect(url_for("home"))


@app.get("/health")
def health():
    return {"status": "healthy"}, 200


if __name__ == "__main__":
    with app.app_context():
        init_db()

    app.run(host="0.0.0.0", port=5000, debug=False)
