import os
import tempfile

import pytest

from app import app, init_db, get_db


@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp()

    app.config["TESTING"] = True
    app.config["DATABASE"] = db_path

    with app.app_context():
        init_db()

    with app.test_client() as client:
        yield client

    os.close(db_fd)
    os.unlink(db_path)


def count_tasks():
    with app.app_context():
        return get_db().execute("SELECT COUNT(*) FROM tasks").fetchone()[0]


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"DevOps Task Manager" in response.data


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "healthy"}


def test_add_task(client):
    response = client.post("/add", data={"task": "Learn DevOps"})
    assert response.status_code == 302
    assert b"Learn DevOps" in client.get("/").data
    assert count_tasks() == 1


def test_empty_task_is_rejected(client):
    client.post("/add", data={"task": "   "})
    assert count_tasks() == 0


def test_complete_task(client):
    client.post("/add", data={"task": "Complete project"})

    with app.app_context():
        task_id = get_db().execute(
            "SELECT id FROM tasks WHERE name = ?", ("Complete project",)
        ).fetchone()["id"]

    assert client.post(f"/complete/{task_id}").status_code == 302

    with app.app_context():
        task = get_db().execute(
            "SELECT completed FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        assert task["completed"] == 1


def test_delete_task(client):
    client.post("/add", data={"task": "Delete me"})

    with app.app_context():
        task_id = get_db().execute(
            "SELECT id FROM tasks WHERE name = ?", ("Delete me",)
        ).fetchone()["id"]

    assert client.post(f"/delete/{task_id}").status_code == 302
    assert count_tasks() == 0