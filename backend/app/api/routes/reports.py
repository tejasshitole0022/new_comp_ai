"""
Reports Routes — /api/reports
CRUD for saved analysis reports.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies.auth import get_current_active_user
from app.services.report_service import get_report, list_reports
from app.services.vector_service import delete_collection
from app.database.mongodb import get_collection
from app.utils.logger import get_logger
from bson import ObjectId

logger = get_logger(__name__)
router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/")
async def list_user_reports(current_user: dict = Depends(get_current_active_user)):
    """List all reports for the current user."""
    return await list_reports(current_user["id"])


@router.get("/{report_id}")
async def fetch_report(
    report_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    report = await get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    return report


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Delete a report and its associated ChromaDB vectors."""
    reports = get_collection("reports")

    report = await reports.find_one({"_id": ObjectId(report_id)})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    # Remove vectors
    delete_collection(report_id)

    # Remove MongoDB documents
    await reports.delete_one({"_id": ObjectId(report_id)})
    await get_collection("competitor_metadata").delete_many({"report_id": report_id})
    await get_collection("chat_sessions").delete_many({"report_id": report_id})

    logger.info("Report %s deleted by user %s", report_id, current_user["id"])
    return {"message": "Report deleted successfully"}
