def transfers_of(client, group_id):
    response = client.get(f"/groups/{group_id}/settlement")
    assert response.status_code == 200
    return {(t["from"], t["to"]): t["amount"] for t in response.json()["transfers"]}


def test_leftover_rupee_goes_to_the_earliest_name(client, make_group, add_expense):
    group_id = make_group()
    add_expense(group_id, "Asha", "100.00", ["Dev", "Rhea", "Asha"])
    assert transfers_of(client, group_id) == {("Dev", "Asha"): "34.00", ("Rhea", "Asha"): "33.00"}


def test_payer_is_owed_the_full_amount_then_owes_their_share(client, make_group, add_expense):
    group_id = make_group()
    add_expense(group_id, "Dev", "100.00", ["Dev", "Rhea", "Asha"])
    assert transfers_of(client, group_id) == {("Rhea", "Dev"): "33.00", ("Asha", "Dev"): "33.00"}


def test_omitted_participants_means_the_whole_group_in_order(client, make_group, add_expense):
    group_id = make_group(participants=("Dev", "Rhea", "Asha"))
    assert add_expense(group_id, "Asha", "100.00").status_code == 201
    assert transfers_of(client, group_id) == {("Dev", "Asha"): "34.00", ("Rhea", "Asha"): "33.00"}


def test_expense_response_lists_the_whole_group_when_omitted(client, make_group, add_expense):
    group_id = make_group()
    body = add_expense(group_id, "Asha", "10").json()
    assert body["participants"] == ["Dev", "Rhea", "Asha"]
    assert body["amount"] == "10.00"


def test_paying_only_for_yourself_creates_no_transfer(client, make_group, add_expense):
    group_id = make_group()
    add_expense(group_id, "Dev", "50.00", ["Dev"])
    assert transfers_of(client, group_id) == {}


def test_two_expenses_are_netted_together(client, make_group, add_expense):
    group_id = make_group()
    add_expense(group_id, "Asha", "100.00", ["Dev", "Rhea", "Asha"])
    add_expense(group_id, "Dev", "30.00", ["Dev", "Rhea", "Asha"])
    assert transfers_of(client, group_id) == {("Dev", "Asha"): "14.00", ("Rhea", "Asha"): "43.00"}


def test_even_split_has_no_leftover(client, make_group, add_expense):
    group_id = make_group(participants=("A", "B"))
    add_expense(group_id, "A", "50.00", ["A", "B"])
    assert transfers_of(client, group_id) == {("B", "A"): "25.00"}


def test_paise_stay_with_the_first_name(client, make_group, add_expense):
    group_id = make_group(participants=("A", "B"))
    add_expense(group_id, "B", "10.50", ["A", "B"])
    assert transfers_of(client, group_id) == {("A", "B"): "5.50"}


def test_one_debtor_can_pay_several_creditors(client, make_group, add_expense):
    group_id = make_group(participants=("A", "B", "C"))
    add_expense(group_id, "A", "30.00", ["A", "C"])
    add_expense(group_id, "B", "20.00", ["B", "C"])
    assert transfers_of(client, group_id) == {("C", "A"): "15.00", ("C", "B"): "10.00"}


def test_apostrophe_names_are_stored_as_given(client, make_group, add_expense):
    group_id = make_group(participants=("O'Brien", "Asha"))
    assert client.get(f"/groups/{group_id}").json()["participants"] == ["O'Brien", "Asha"]
    add_expense(group_id, "Asha", "10.00", ["O'Brien", "Asha"])
    assert transfers_of(client, group_id) == {("O'Brien", "Asha"): "5.00"}


def test_group_name_with_a_quote_is_safe(client):
    response = client.post("/groups", json={"name": "Bob's trip'); --", "participants": ["Bob"]})
    assert response.status_code == 201
    assert client.get(f"/groups/{response.json()['id']}").json()["name"] == "Bob's trip'); --"


def test_summary_when_settled(client, make_group):
    group_id = make_group()
    summary = client.get(f"/groups/{group_id}/summary").json()
    assert summary == {"summary": "Friday dinner is settled"}


def test_summary_lists_transfers(client, make_group, add_expense, monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    group_id = make_group(participants=("A", "B"))
    add_expense(group_id, "A", "10.00")
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert summary == "Friday dinner | B pays A INR 5.00"
