from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.currency_utils import format_paise, parse_amount
from app.db import insert_expense, list_expenses
from app.exceptions import BadInput
from app.models import expense_payload
from app.notifications import format_summary
from app.routes_groups import clean_name, require_group
from app.settlement_engine import settle

router = APIRouter()


def _participants(chosen, members):
    if chosen is None:
        return list(members)
    if not isinstance(chosen, list) or not chosen:
        raise BadInput("participants")
    names = [clean_name(person, "participant") for person in chosen]
    if len(set(names)) != len(names) or any(name not in members for name in names):
        raise BadInput("participant")
    return names


def _description(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise BadInput("description")
    return value.strip()


def _check_expense(payload, members):
    payer = clean_name(payload.get("payer"), "payer")
    if payer not in members:
        raise BadInput("payer")
    amount = format_paise(parse_amount(payload.get("amount")))
    description = _description(payload.get("description"))
    return payer, amount, description, _participants(payload.get("participants"), members)


@router.post("/groups/{group_id}/expenses")
def post_expense(group_id: int, payload: dict):
    group = require_group(group_id)
    payer, amount, description, participants = _check_expense(payload, group["participants"])
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    return JSONResponse(
        status_code=201,
        content=expense_payload(expense_id, payer, amount, description, participants),
    )


@router.get("/groups/{group_id}/settlement")
def read_settlement(group_id: int):
    group = require_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"transfers": transfers})


@router.get("/groups/{group_id}/summary")
def read_summary(group_id: int):
    group = require_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
