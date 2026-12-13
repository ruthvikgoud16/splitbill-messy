import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    return TestClient(create_app())


@pytest.fixture
def make_group(client):
    def make(name="Friday dinner", participants=("Dev", "Rhea", "Asha")):
        response = client.post("/groups", json={"name": name, "participants": list(participants)})
        assert response.status_code == 201
        return response.json()["id"]

    return make


@pytest.fixture
def add_expense(client):
    def add(group_id, payer, amount, participants=None, description="dinner"):
        body = {"payer": payer, "amount": amount, "description": description}
        if participants is not None:
            body["participants"] = participants
        return client.post(f"/groups/{group_id}/expenses", json=body)

    return add
