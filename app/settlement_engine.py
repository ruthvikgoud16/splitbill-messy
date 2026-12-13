from app.currency_utils import format_paise, parse_amount


def split_shares(total, count):
    """Split paise into whole-rupee shares. Each leftover rupee goes to the earlier names."""
    base, extra = divmod(total // 100, count)
    shares = [(base + (1 if index < extra else 0)) * 100 for index in range(count)]
    shares[0] += total % 100
    return shares


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        total = parse_amount(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] += total
        for person, share in zip(participants, split_shares(total, len(participants)), strict=True):
            balances[person] -= share
    return balances


def _sorted_side(balances, sign):
    return sorted((sign * amount, name) for name, amount in balances.items() if sign * amount > 0)


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = _sorted_side(balances, -1)
    creditors = _sorted_side(balances, 1)
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        transfers.append({"from": debtor, "to": creditor, "amount": format_paise(paid)})
        debtors[i] = (owed - paid, debtor)
        creditors[j] = (due - paid, creditor)
        i += debtors[i][0] == 0
        j += creditors[j][0] == 0
    return transfers
