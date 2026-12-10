"""Require ingestion/bootstrap before handling data requests."""

from fastapi import HTTPException, status

from app.services.startup import status, wait_until_ready


async def require_ready() -> None:
    if status.ready:
        return
    if status.error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service failed during startup. Check API logs.",
        )
    try:
        await wait_until_ready(timeout=900.0)
    except TimeoutError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service is still starting (loading embeddings). Retry shortly.",
        ) from None
    if status.error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service failed during startup. Check API logs.",
        )