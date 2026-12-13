import runpy

import pytest

from app.config import currency_label, database_path
from app.currency_utils import format_paise, parse_amount
from app.exceptions import BadInput
from app.notifications import format_summary
from app.settlement_engine import balances_for, settle, split_shares


@pytest.mark.parametrize(
    "text, paise",
    [("100.00", 10000), ("0.01", 1), (" 5 ", 500), ("2.5", 250), (7, 700), (1.25, 125)],
)
def test_parse_amount(text, paise):
    assert parse_amount(text) == paise


@pytest.mark.parametrize("bad", ["x", "0", "-1", "nan", "inf", "1.001", True, None, {}])
def test_parse_amount_refuses(bad):
    with pytest.raises(BadInput):
        parse_amount(bad)


def test_format_paise():
    assert [format_paise(n) for n in (0, 5, 100, 12345)] == ["0.00", "0.05", "1.00", "123.45"]


@pytest.mark.parametrize(
    "total, shares",
    [
        (10000, [3400, 3300, 3300]),
        (500, [200, 200, 100]),
        (1050, [450, 300, 300]),
        (200, [100, 100, 0]),
    ],
)
def test_split_shares_first_bill(total, shares):
    assert split_shares(total, ["A", "B", "C"], {}) == shares


def test_leftover_rupees_rotate_to_the_smallest_count():
    counts = {}
    people = ["Dev", "Rhea", "Asha"]
    assert split_shares(10000, people, counts) == [3400, 3300, 3300]
    assert split_shares(10000, people, counts) == [3300, 3400, 3300]
    assert split_shares(10000, people, counts) == [3300, 3300, 3400]
    assert counts == {"Dev": 1, "Rhea": 1, "Asha": 1}


def test_paise_do_not_change_the_count():
    counts = {}
    assert split_shares(1050, ["Rhea", "Dev"], counts) == [550, 500]
    assert counts == {}


def test_people_off_the_expense_are_skipped():
    counts = {"A": 5}
    assert split_shares(1000, ["A", "B", "C"], counts) == [300, 400, 300]
    assert counts == {"A": 5, "B": 1}


def test_empty_participants_means_everyone():
    expenses = [{"payer": "A", "amount": "10.00", "participants": []}]
    assert balances_for(expenses, ["A", "B"]) == {"A": 500, "B": -500}
    assert settle(expenses, ["A", "B"]) == [{"from": "B", "to": "A", "amount": "5.00"}]


def test_settle_with_nothing_to_do():
    assert settle([], ["A", "B"]) == []


def test_summary_helpers():
    assert format_summary("Trip", []) == "Trip is settled"
    transfer = {"from": "A", "to": "B", "amount": "1.00"}
    assert format_summary("Trip", [transfer]) == "Trip | A pays B Rs 1.00"


def test_config_defaults(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert database_path() == "splitbill.db"
    assert currency_label() == "Rs"


def test_demo_prints_the_expected_settlement(capsys):
    runpy.run_module("app.demo", run_name="__main__")
    out = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in out
    assert "Rhea pays Asha ₹33.00" in out
