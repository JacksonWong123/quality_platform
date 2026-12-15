from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/healthz", include_in_schema=False)
async def health(request: Request):
    return {"status": "ok", "bugs": sorted(request.app.state.bugs)}
