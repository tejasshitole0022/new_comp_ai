"""
Analysis Routes — /api/analysis
Triggers the full competitor analysis pipeline.
"""

from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from pydantic import BaseModel, HttpUrl

from app.api.dependencies.auth import get_current_active_user
from app.services.report_service import create_report, get_report, list_reports
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


class AnalysisRequest(BaseModel):
    url: str  # company website URL to analyse


@router.post("/start")
async def start_analysis(
    body: AnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_active_user),
):
    """
    Kick off a full competitor analysis in the background.
    Returns immediately with a report_id so the frontend can poll.
    """
    user_id = current_user["id"]
    logger.info("Analysis requested by user=%s for URL=%s", user_id, body.url)

    # Run in background so the endpoint returns immediately
    background_tasks.add_task(create_report, user_id=user_id, source_url=body.url)

    # We can't get the report_id from a background task directly,
    # so we create the placeholder here first.
    from app.database.mongodb import get_collection
    from datetime import datetime

    reports = get_collection("reports")
    placeholder = {
        "user_id": user_id,
        "source_url": body.url,
        "competitors": [],
        "report_markdown": "",
        "created_at": datetime.utcnow(),
        "status": "queued",
    }
    result = await reports.insert_one(placeholder)
    report_id = str(result.inserted_id)

    return {
        "report_id": report_id,
        "status": "queued",
        "message": "Analysis started. Poll /api/analysis/report/{report_id} for status.",
    }


@router.post("/run")
async def run_analysis_sync(
    body: AnalysisRequest,
    current_user: dict = Depends(get_current_active_user),
):
    """
    Synchronous version — waits for the full pipeline to complete.
    Use for testing or small jobs. May time out on slow sites.
    """
    user_id = current_user["id"]
    logger.info("Sync analysis requested by user=%s for URL=%s", user_id, body.url)
    result = await create_report(user_id=user_id, source_url=body.url)
    return result


@router.get("/report/{report_id}")
async def get_report_status(
    report_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Fetch a report by ID — includes status and markdown if done."""
    report = await get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    return report


@router.get("/reports")
async def get_all_reports(
    current_user: dict = Depends(get_current_active_user),
):
    """List all reports for the logged-in user."""
    return await list_reports(current_user["id"])
