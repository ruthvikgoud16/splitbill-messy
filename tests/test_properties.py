import random

from app.currency_utils import format_paise
from app.settlement_engine import balances_for, settle, split_shares

NAMES = ["Asha", "Dev", "Rhea", "O'Brien", "Meera", "Zed"]


def random_expenses(rng, members):
    expenses = []
    for _ in range(rng.randint(0, 6)):
        chosen = rng.sample(members, rng.randint(1, len(members)))
        expenses.append(
            {
                "payer": rng.choice(members),
                "amount": format_paise(rng.randint(1, 500000)),
                "participants": chosen,
            }
        )
    return expenses


def test_shares_always_add_up_and_stay_within_one_rupee():
    rng = random.Random(1)
    for _ in range(500):
        count = rng.randint(1, 12)
        people = NAMES[: min(count, len(NAMES))]
        counts = {}
        for _ in range(rng.randint(1, 5)):
            total = rng.randint(1, 10**7)
            shares = split_shares(total, people, counts)
            assert sum(shares) == total
            assert all(share >= 0 for share in shares)
            rest = shares[1:]
            assert max(rest, default=0) - min(rest, default=0) <= 100
        assert max(counts.values(), default=0) - min(counts.values(), default=0) <= len(people)


def test_settlement_conserves_money_and_clears_every_balance():
    rng = random.Random(2)
    for _ in range(300):
        members = rng.sample(NAMES, rng.randint(2, len(NAMES)))
        expenses = random_expenses(rng, members)
        balances = balances_for(expenses, members)
        assert sum(balances.values()) == 0
        for transfer in settle(expenses, members):
            paise = int(transfer["amount"].replace(".", ""))
            assert paise > 0
            balances[transfer["from"]] += paise
            balances[transfer["to"]] -= paise
        assert set(balances.values()) <= {0}


def test_settlement_never_pays_oneself_and_is_small():
    rng = random.Random(3)
    for _ in range(300):
        members = rng.sample(NAMES, rng.randint(2, len(NAMES)))
        transfers = settle(random_expenses(rng, members), members)
        assert all(t["from"] != t["to"] for t in transfers)
        assert len(transfers) <= len(members) - 1


JUNK = [None, True, 0, -1, 1.5, "", " ", "x", "100.00", [], {}, [None], ["Dev"], {"a": 1}]


def test_api_never_answers_500_to_junk(client, make_group):
    rng = random.Random(4)
    group_id = make_group()
    paths = ["/groups", f"/groups/{group_id}/expenses"]
    keys = ["name", "participants", "payer", "amount", "description"]
    for _ in range(400):
        body = {key: rng.choice(JUNK) for key in rng.sample(keys, rng.randint(0, len(keys)))}
        response = client.post(rng.choice(paths), json=body)
        assert response.status_code < 500
    assert client.get(f"/groups/{group_id}/settlement").status_code == 200
