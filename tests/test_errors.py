import pytest


@pytest.mark.parametrize("path", ["/groups/99", "/groups/99/settlement", "/groups/99/summary"])
def test_missing_group_is_404(client, path):
    assert client.get(path).status_code == 404


def test_expense_on_missing_group_is_404(client, add_expense):
    assert add_expense(99, "Asha", "10.00").status_code == 404


@pytest.mark.parametrize(
    "amount",
    ["abc", "", "0", "0.00", "-5.00", "nan", "inf", "10.005", None, True, [], "1e999999"],
)
def test_bad_amount_is_a_refusal(client, make_group, add_expense, amount):
    group_id = make_group()
    assert add_expense(group_id, "Asha", amount).status_code in (400, 422)


def test_missing_amount_is_a_refusal(client, make_group):
    group_id = make_group()
    response = client.post(f"/groups/{group_id}/expenses", json={"payer": "Asha"})
    assert response.status_code in (400, 422)


def test_numeric_amount_is_accepted(client, make_group, add_expense):
    group_id = make_group()
    assert add_expense(group_id, "Asha", 12.5).json()["amount"] == "12.50"


@pytest.mark.parametrize("payer", ["Zed", "", "   ", None, 7])
def test_bad_payer_is_a_refusal(client, make_group, add_expense, payer):
    group_id = make_group()
    assert add_expense(group_id, payer, "10.00").status_code in (400, 422)


@pytest.mark.parametrize(
    "participants",
    [["Zed"], [], ["Dev", "Dev"], "Dev", [""], [3]],
)
def test_bad_participants_are_a_refusal(client, make_group, add_expense, participants):
    group_id = make_group()
    assert add_expense(group_id, "Asha", "10.00", participants).status_code in (400, 422)


def test_description_must_be_text(client, make_group, add_expense):
    group_id = make_group()
    assert add_expense(group_id, "Asha", "10.00", description=5).status_code in (400, 422)


def test_description_is_optional(client, make_group):
    group_id = make_group()
    body = {"payer": "Asha", "amount": "10.00"}
    response = client.post(f"/groups/{group_id}/expenses", json=body)
    assert response.status_code == 201
    assert response.json()["description"] == ""


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "participants": ["A"]},
        {"name": "   ", "participants": ["A"]},
        {"name": None, "participants": ["A"]},
        {"participants": ["A"]},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": "A"},
        {"name": "Trip", "participants": [""]},
        {"name": "Trip", "participants": ["A", "  "]},
        {"name": "Trip", "participants": [1]},
        {"name": "Trip", "participants": ["A", "A"]},
        {"name": "Trip"},
    ],
)
def test_bad_group_is_a_refusal(client, body):
    assert client.post("/groups", json=body).status_code in (400, 422)


def test_non_object_bodies_are_refused(client, make_group):
    group_id = make_group()
    assert client.post("/groups", json=[1]).status_code in (400, 422)
    assert client.post(f"/groups/{group_id}/expenses", json=[1]).status_code in (400, 422)


def test_group_response_shape(client):
    response = client.post("/groups", json={"name": " Trip ", "participants": [" A ", "B"]})
    assert response.status_code == 201
    body = response.json()
    assert (body["name"], body["participants"]) == ("Trip", ["A", "B"])
    assert client.get(f"/groups/{body['id']}").json() == body
