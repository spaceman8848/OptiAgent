"""Report API routes — generate and retrieve test reports."""
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response

from server.agent.session_manager import get_session_manager
from server.report.generator import ReportGenerator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"])

_generator = ReportGenerator()
_session_manager = get_session_manager()


@router.get("/{session_id}")
async def get_report(session_id: str, fmt: str = Query("html", description="html | pdf | json")):
    """Get test report for a session."""
    session = _session_manager.get_session_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    results = _session_manager.get_results(session_id)

    if fmt == "json":
        return JSONResponse(content={"session": session.model_dump(mode="json"), "results": [r.model_dump(mode="json") for r in results]})

    if fmt == "pdf":
        pdf_bytes = _generator.generate_customer_pdf(session, results)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="report_{session_id[:8]}.pdf"'},
        )

    # Default: HTML engineer report
    html = _generator.generate_engineer_html(session, results)
    return HTMLResponse(content=html)


@router.get("/{session_id}/pdf")
async def download_pdf(session_id: str):
    """Download customer PDF report."""
    session = _session_manager.get_session_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    results = _session_manager.get_results(session_id)
    pdf_bytes = _generator.generate_customer_pdf(session, results)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="customer_report_{session_id[:8]}.pdf"'},
    )


@router.get("/dashboard/summary")
async def get_dashboard(
    user_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
):
    """Get management dashboard data (yield trends, batch comparison)."""
    data = _generator.generate_dashboard_data(user_id=user_id, limit=limit)
    return JSONResponse(content=data)
