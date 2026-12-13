from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.exceptions import BadInput, NotFound
from app.routes_expenses import router as expenses_router
from app.routes_groups import router as groups_router


def _bad_input(request, exc):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


def _not_found(request, exc):
    return JSONResponse(status_code=404, content={"detail": "group not found"})


def create_app() -> FastAPI:
    application = FastAPI(title="SplitBill")
    application.add_exception_handler(BadInput, _bad_input)
    application.add_exception_handler(NotFound, _not_found)
    application.include_router(groups_router)
    application.include_router(expenses_router)
    return application
