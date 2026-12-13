from app.currency_utils import format_paise, parse_amount


def split_shares(total, participants, counts):
    """Split paise into whole-rupee shares and hand out the leftover rupees.

    Each leftover rupee goes to the participants with the fewest leftovers so far,
    ties to the earlier name. Anything under one rupee stays with the first name and
    is not counted. `counts` is updated in place.
    """
    rupees, paise = divmod(total, 100)
    base, extra = divmod(rupees, len(participants))
    shares = [base * 100] * len(participants)
    ranked = sorted(range(len(participants)), key=lambda i: (counts.get(participants[i], 0), i))
    for index in ranked[:extra]:
        shares[index] += 100
        counts[participants[index]] = counts.get(participants[index], 0) + 1
    shares[0] += paise
    return shares


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    counts = {}
    for expense in expenses:
        total = parse_amount(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] += total
        shares = split_shares(total, participants, counts)
        for person, share in zip(participants, shares, strict=True):
            balances[person] -= share
    return balances


def _in_group_order(balances, members, sign):
    return [[sign * balances[name], name] for name in members if sign * balances[name] > 0]


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = _in_group_order(balances, members, -1)
    creditors = _in_group_order(balances, members, 1)
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        paid = min(debtors[i][0], creditors[j][0])
        transfers.append(
            {"from": debtors[i][1], "to": creditors[j][1], "amount": format_paise(paid)}
        )
        debtors[i][0] -= paid
        creditors[j][0] -= paid
        i += debtors[i][0] == 0
        j += creditors[j][0] == 0
    return transfers
