from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db import get_group, insert_group
from app.exceptions import BadInput, NotFound
from app.models import group_payload

router = APIRouter()


def clean_name(value, field):
    if not isinstance(value, str) or not value.strip():
        raise BadInput(field)
    return value.strip()


def _clean_people(people):
    if not isinstance(people, list) or not people:
        raise BadInput("participants")
    cleaned = [clean_name(person, "participant") for person in people]
    if len(set(cleaned)) != len(cleaned):
        raise BadInput("duplicate")
    return cleaned


def _require_name(payload):
    name = clean_name(payload.get("name"), "name")
    return name, _clean_people(payload.get("participants"))


def require_group(group_id):
    group = get_group(group_id)
    if group is None:
        raise NotFound(group_id)
    return group


@router.post("/groups")
def post_group(payload: dict):
    name, participants = _require_name(payload)
    group_id = insert_group(name, participants)
    return JSONResponse(status_code=201, content=group_payload(group_id, name, participants))


@router.get("/groups/{group_id}")
def read_group(group_id: int):
    return JSONResponse(content=require_group(group_id))
