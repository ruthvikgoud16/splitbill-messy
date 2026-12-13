import pytest

from app.settlement_engine import settle

GROUP = ["Dev", "Rhea", "Asha"]


def bill(payer, amount, participants):
    return {"payer": payer, "amount": amount, "participants": participants}


def owed(expenses, members=GROUP):
    return {(t["from"], t["to"]): t["amount"] for t in settle(expenses, members)}


def test_one_dinner():
    result = owed([bill("Asha", "100.00", GROUP)])
    assert result == {("Dev", "Asha"): "34.00", ("Rhea", "Asha"): "33.00"}


def test_second_dinner_moves_the_rupee_on():
    dinner = bill("Asha", "100.00", GROUP)
    assert owed([dinner, dinner]) == {("Dev", "Asha"): "67.00", ("Rhea", "Asha"): "67.00"}


def test_paise_do_not_count_as_a_leftover_rupee():
    expenses = [
        bill("Asha", "100.00", GROUP),
        bill("Rhea", "10.50", ["Rhea", "Dev"]),
        bill("Asha", "100.00", GROUP),
    ]
    assert owed(expenses) == {("Dev", "Asha"): "72.00", ("Rhea", "Asha"): "62.00"}


def test_settlement_walks_the_group_in_order():
    members = ["Dev", "Rhea", "Asha", "Kabir"]
    expenses = [bill("Kabir", "200.00", ["Dev", "Rhea"]), bill("Asha", "100.00", ["Dev", "Rhea"])]
    assert settle(expenses, members) == [
        {"from": "Dev", "to": "Asha", "amount": "100.00"},
        {"from": "Dev", "to": "Kabir", "amount": "50.00"},
        {"from": "Rhea", "to": "Kabir", "amount": "150.00"},
    ]


def test_ties_go_to_the_earlier_name_on_this_expense():
    members = ["A", "B", "C"]
    result = settle([bill("C", "100.00", ["C", "B", "A"])], members)
    assert result == [
        {"from": "A", "to": "C", "amount": "33.00"},
        {"from": "B", "to": "C", "amount": "33.00"},
    ]


@pytest.mark.parametrize("repeat", [1, 2, 3, 6])
def test_leftover_rupees_even_out_over_time(repeat):
    expenses = [bill("Asha", "100.00", GROUP)] * repeat
    balances = {t["from"]: float(t["amount"]) for t in settle(expenses, GROUP)}
    assert abs(balances["Dev"] - balances["Rhea"]) <= 1.0
