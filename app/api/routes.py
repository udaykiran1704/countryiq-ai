import logging
import time

from fastapi import APIRouter, HTTPException

from app.agents.graph import agent
from app.schemas.country import CountryQueryRequest, CountryQueryResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["query"])


@router.post("/query", response_model=CountryQueryResponse)
async def query_country(request: CountryQueryRequest):
    start = time.monotonic()
    logger.info("Query received: %s", request.question[:100])

    try:
        result = await agent.ainvoke({"question": request.question})
    except Exception as exc:
        logger.error("Agent execution failed: %s", exc)
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your question.",
        )

    elapsed = time.monotonic() - start
    logger.info("Query processed in %.2fs", elapsed)

    if result.get("error"):
        return CountryQueryResponse(
            question=request.question,
            answer=result["error"],
            country=result.get("country"),
            success=False,
            error=result["error"],
        )

    if result.get("clarification") and not result.get("answer"):
        return CountryQueryResponse(
            question=request.question,
            answer=result["clarification"],
            country=result.get("country"),
            success=False,
            error=result["clarification"],
        )

    country_data = result.get("country_data")
    data_dict = None
    if country_data:
        fields = result.get("requested_fields", [])
        if fields:
            data_dict = {}
            for field in fields:
                value = getattr(country_data, field, None)
                if value is not None and value != [] and value != {}:
                    data_dict[field] = value
        else:
            data_dict = country_data.model_dump(exclude_none=True)

    return CountryQueryResponse(
        question=request.question,
        answer=result.get("answer", "No answer could be generated."),
        country=result.get("country"),
        data=data_dict,
        requested_fields=result.get("requested_fields", []),
        success=True,
    )
