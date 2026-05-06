"""VizEngine — generates ECharts option JSON from natural language queries."""
import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class VizEngine:
    """Converts test result data into ECharts-compatible option dicts."""

    def bar_chart(
        self,
        title: str,
        categories: List[str],
        values: List[float],
        spec_min: Optional[float] = None,
        spec_max: Optional[float] = None,
        unit: str = "",
    ) -> Dict[str, Any]:
        """Generate a bar chart with optional spec limit lines."""
        series = [
            {
                "name": "测量值",
                "type": "bar",
                "data": values,
                "itemStyle": {"color": "#4ECDC4"},
            }
        ]
        mark_lines = []
        if spec_min is not None:
            mark_lines.append({"yAxis": spec_min, "name": "规格下限", "lineStyle": {"color": "#FF6B6B"}})
        if spec_max is not None:
            mark_lines.append({"yAxis": spec_max, "name": "规格上限", "lineStyle": {"color": "#FF6B6B"}})
        if mark_lines:
            series[0]["markLine"] = {"data": mark_lines}

        return {
            "title": {"text": title, "textStyle": {"color": "#e0e0e0"}},
            "tooltip": {"trigger": "axis"},
            "xAxis": {"type": "category", "data": categories, "axisLabel": {"color": "#e0e0e0"}},
            "yAxis": {"type": "value", "name": unit, "axisLabel": {"color": "#e0e0e0"}},
            "series": series,
            "backgroundColor": "#1a1a2e",
        }

    def line_chart(
        self,
        title: str,
        x_data: List[Any],
        series_data: Dict[str, List[float]],
        unit: str = "",
    ) -> Dict[str, Any]:
        """Generate a multi-series line chart."""
        series = []
        colors = ["#4ECDC4", "#FFE66D", "#FF6B6B", "#A8E6CF", "#FFEAA7"]
        for i, (name, data) in enumerate(series_data.items()):
            series.append({
                "name": name,
                "type": "line",
                "data": data,
                "smooth": True,
                "itemStyle": {"color": colors[i % len(colors)]},
            })
        return {
            "title": {"text": title, "textStyle": {"color": "#e0e0e0"}},
            "tooltip": {"trigger": "axis"},
            "legend": {"data": list(series_data.keys()), "textStyle": {"color": "#e0e0e0"}},
            "xAxis": {"type": "category", "data": x_data, "axisLabel": {"color": "#e0e0e0"}},
            "yAxis": {"type": "value", "name": unit, "axisLabel": {"color": "#e0e0e0"}},
            "series": series,
            "backgroundColor": "#1a1a2e",
        }

    def yield_trend_chart(self, dates: List[str], yields: List[float]) -> Dict[str, Any]:
        """Generate a yield trend line chart."""
        return self.line_chart(
            title="良率趋势",
            x_data=dates,
            series_data={"良率 (%)": yields},
            unit="%",
        )

    def results_summary_chart(
        self,
        skill_names: List[str],
        values: List[float],
        spec_mins: List[Optional[float]],
        spec_maxs: List[Optional[float]],
        unit: str = "",
    ) -> Dict[str, Any]:
        """Generate a results summary chart with pass/fail color coding."""
        colors = []
        for v, lo, hi in zip(values, spec_mins, spec_maxs):
            if lo is None and hi is None:
                colors.append("#4ECDC4")
            elif (lo is None or v >= lo) and (hi is None or v <= hi):
                colors.append("#4ECDC4")  # green — pass
            else:
                colors.append("#FF6B6B")  # red — fail
        return {
            "title": {"text": "测试结果汇总", "textStyle": {"color": "#e0e0e0"}},
            "tooltip": {"trigger": "axis"},
            "xAxis": {
                "type": "category",
                "data": skill_names,
                "axisLabel": {"color": "#e0e0e0", "rotate": 30},
            },
            "yAxis": {"type": "value", "name": unit, "axisLabel": {"color": "#e0e0e0"}},
            "series": [
                {
                    "type": "bar",
                    "data": [{"value": v, "itemStyle": {"color": c}} for v, c in zip(values, colors)],
                }
            ],
            "backgroundColor": "#1a1a2e",
        }
