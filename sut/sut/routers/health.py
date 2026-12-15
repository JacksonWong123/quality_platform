from fastapi import APIRouter, Request

from sut.bugs import BUGS

router = APIRouter()


@router.get("/healthz", include_in_schema=False)
async def health(request: Request):
    return {
        "status": "ok",
        "bugs": sorted(request.app.state.bugs),
        "known": {name: info.endpoints for name, info in BUGS.items()},
    }
