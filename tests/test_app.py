import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
import app as task_app


@pytest.fixture
def client(tmp_path):
    database = tmp_path / "test_tasks.sqlite3"
    task_app.app.config["DATABASE"] = str(database)

    with task_app.app.app_context():
        task_app.init_db()

    return task_app.app.test_client()


def test_homepage_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"DevOps Task Manager" in response.data


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_add_task(client):
    response = client.post("/add", data={"task": "Learn Docker"})
    assert response.status_code == 302

    with task_app.app.app_context():
        task = task_app.get_db().execute(
            "SELECT * FROM tasks"
        ).fetchone()
        assert task["name"] == "Learn Docker"
        assert task["completed"] == 0


def test_complete_task(client):
    client.post("/add", data={"task": "Learn CI/CD"})
    response = client.post("/complete/1")
    assert response.status_code == 302

    with task_app.app.app_context():
        task = task_app.get_db().execute(
            "SELECT * FROM tasks WHERE id = 1"
        ).fetchone()
        assert task["completed"] == 1


def test_delete_task(client):
    client.post("/add", data={"task": "Temporary task"})
    response = client.post("/delete/1")
    assert response.status_code == 302

    with task_app.app.app_context():
        tasks = task_app.get_db().execute(
            "SELECT * FROM tasks"
        ).fetchall()
        assert len(tasks) == 0