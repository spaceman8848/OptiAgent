"""ReportGenerator — generates engineer HTML, customer PDF, and dashboard JSON."""
import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

from shared.models.skill_result import SkillResult, TestStatus
from shared.models.test_session import TestSession

logger = logging.getLogger(__name__)

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")


def _jinja_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(["html"]),
    )


class ReportGenerator:
    """Generates three types of reports: engineer HTML, customer PDF, management dashboard."""

    def __init__(self):
        self._env = _jinja_env()

    def generate_engineer_html(
        self, session: TestSession, results: List[SkillResult]
    ) -> str:
        """Render a full engineer-facing HTML report."""
        template = self._env.get_template("engineer.html")
        passed = sum(1 for r in results if r.status == TestStatus.PASS)
        failed = sum(1 for r in results if r.status == TestStatus.FAIL)
        errors = sum(1 for r in results if r.status == TestStatus.ERROR)
        return template.render(
            session=session,
            results=results,
            passed=passed,
            failed=failed,
            errors=errors,
            total=len(results),
            generated_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        )

    def generate_customer_pdf(
        self, session: TestSession, results: List[SkillResult]
    ) -> bytes:
        """Render customer-facing MSA report as PDF bytes."""
        template = self._env.get_template("customer_msa.html")
        passed = sum(1 for r in results if r.status == TestStatus.PASS)
        failed = sum(1 for r in results if r.status == TestStatus.FAIL)
        overall = "PASS" if failed == 0 and len(results) > 0 else "FAIL"
        html = template.render(
            session=session,
            results=results,
            passed=passed,
            failed=failed,
            total=len(results),
            overall=overall,
            generated_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        )
        try:
            from weasyprint import HTML as WeasyprintHTML
            return WeasyprintHTML(string=html).write_pdf()
        except ImportError:
            logger.warning("weasyprint not installed — returning HTML as bytes fallback")
            return html.encode("utf-8")
        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            return html.encode("utf-8")

    def generate_dashboard_data(
        self,
        user_id: Optional[str] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Return JSON data for management ECharts dashboard."""
        from server.agent.session_manager import get_session_manager
        sm = get_session_manager()
        sessions = sm.list_sessions()
        if user_id:
            sessions = [s for s in sessions if s.user_id == user_id]
        sessions = sessions[-limit:]

        session_summaries = []
        yield_by_date: Dict[str, Dict[str, int]] = {}

        for s in sessions:
            results = sm.get_results(s.session_id)
            total = len(results)
            passed = sum(1 for r in results if r.status == TestStatus.PASS)
            failed = total - passed
            date_key = s.start_time.strftime("%Y-%m-%d") if s.start_time else "unknown"

            if date_key not in yield_by_date:
                yield_by_date[date_key] = {"passed": 0, "total": 0}
            yield_by_date[date_key]["passed"] += passed
            yield_by_date[date_key]["total"] += total

            session_summaries.append({
                "session_id": s.session_id,
                "user_id": s.user_id,
                "module_type": s.module_type or "Unknown",
                "station_id": s.station_id or "",
                "start_time": s.start_time.isoformat() if s.start_time else "",
                "status": s.status.value,
                "total": total,
                "passed": passed,
                "failed": failed,
                "yield_pct": round(passed / total * 100, 1) if total > 0 else 0,
            })

        # Build yield trend chart data
        dates = sorted(yield_by_date.keys())
        yield_trend = {
            "dates": dates,
            "yields": [
                round(yield_by_date[d]["passed"] / yield_by_date[d]["total"] * 100, 1)
                if yield_by_date[d]["total"] > 0 else 0
                for d in dates
            ],
        }

        return {
            "sessions": session_summaries,
            "yield_trend": yield_trend,
            "summary": {
                "total_sessions": len(session_summaries),
                "total_tests": sum(s["total"] for s in session_summaries),
                "overall_yield": round(
                    sum(s["passed"] for s in session_summaries)
                    / max(sum(s["total"] for s in session_summaries), 1)
                    * 100,
                    1,
                ),
            },
        }
