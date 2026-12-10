"""
Report Service — Generates JSON and PDF reports from business intelligence.
"""

import os
import re
import json
from datetime import datetime, timezone
from backend.config import settings
from backend.services import business_decision_service

REPORTS_DIR = os.path.join(str(settings.STORAGE_DIR), "reports")


def _ensure_reports_dir():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def _safe_id(dataset_id: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in dataset_id)


def _safe_filename(dataset_id: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"datapilot_report_{_safe_id(dataset_id)}_{ts}"


# ------------------------------------------------------------------
# JSON Report
# ------------------------------------------------------------------

def generate_json_report(dataset_id: str, model_id: str = None, db=None) -> dict:
    decision = business_decision_service.get_business_decision(dataset_id, model_id, db)
    executive = business_decision_service.get_executive_summary(dataset_id, model_id, db)

    return {
        "report_type": "business_intelligence",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_id": dataset_id,
        "model_id": model_id,
        "executive_summary": executive,
        "overview": decision["overview"],
        "data_health": decision["data_health"],
        "model_performance": decision["model_performance"],
        "prediction_insights": decision["prediction_insights"],
        "risk_summary": decision["risk_summary"],
        "top_drivers": decision["top_drivers"],
        "recommendations": decision["recommendations"],
        "decision": decision["decision"],
    }


# ------------------------------------------------------------------
# PDF Report
# ------------------------------------------------------------------

def generate_pdf_report(dataset_id: str, model_id: str = None, db=None) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import inch, mm
    from reportlab.lib.colors import HexColor
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    _ensure_reports_dir()
    filename = _safe_filename(dataset_id) + ".pdf"
    filepath = os.path.join(REPORTS_DIR, filename)

    report_data = generate_json_report(dataset_id, model_id, db)
    executive = report_data["executive_summary"]
    overview = report_data["overview"]
    health = report_data["data_health"]
    model_perf = report_data["model_performance"]
    risk = report_data["risk_summary"]
    drivers = report_data["top_drivers"]
    recs = report_data["recommendations"]
    decision = report_data["decision"]

    doc = SimpleDocTemplate(filepath, pagesize=A4, topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    elements = []

    title_style = ParagraphStyle("Title2", parent=styles["Title"], fontSize=22, spaceAfter=6, textColor=HexColor("#1a1a2e"))
    subtitle_style = ParagraphStyle("Subtitle2", parent=styles["Normal"], fontSize=12, textColor=HexColor("#666666"), spaceAfter=20, alignment=TA_CENTER)
    heading_style = ParagraphStyle("Heading2", parent=styles["Heading2"], fontSize=14, textColor=HexColor("#16213e"), spaceBefore=16, spaceAfter=8)
    body_style = ParagraphStyle("Body2", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=6)
    bullet_style = ParagraphStyle("Bullet2", parent=styles["Normal"], fontSize=10, leading=14, leftIndent=20, spaceAfter=4)

    elements.append(Paragraph("DATAPILOT AI", title_style))
    elements.append(Paragraph("Business Intelligence Report", subtitle_style))
    elements.append(Paragraph(f"Generated: {report_data['generated_at']}", subtitle_style))
    elements.append(Spacer(1, 20))

    # 1. Executive Summary
    elements.append(Paragraph("1. Executive Summary", heading_style))
    elements.append(Paragraph(f"<b>{executive['headline']}</b>", body_style))
    elements.append(Paragraph(executive["summary"], body_style))
    elements.append(Spacer(1, 8))

    if executive.get("key_findings"):
        elements.append(Paragraph("<b>Key Findings:</b>", body_style))
        for finding in executive["key_findings"]:
            elements.append(Paragraph(f"- {finding}", bullet_style))

    if executive.get("risks"):
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("<b>Risks:</b>", body_style))
        for risk_item in executive["risks"]:
            elements.append(Paragraph(f"- {risk_item}", bullet_style))

    if executive.get("recommended_actions"):
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("<b>Recommended Actions:</b>", body_style))
        for action in executive["recommended_actions"]:
            elements.append(Paragraph(f"- {action}", bullet_style))

    # 2. Dataset Overview
    elements.append(Paragraph("2. Dataset Overview", heading_style))
    overview_data = [
        ["Metric", "Value"],
        ["Dataset Name", str(overview.get("dataset_name", "N/A"))],
        ["Rows", str(overview.get("rows", "N/A"))],
        ["Columns", str(overview.get("columns", "N/A"))],
        ["Quality Score", f"{overview.get('quality_score', 'N/A')}/100"],
        ["Experiments", str(overview.get("total_experiments", 0))],
        ["Models Trained", str(overview.get("models_trained", 0))],
    ]
    t = Table(overview_data, colWidths=[3 * inch, 3 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#16213e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#ffffff")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#f8f9fa"), HexColor("#ffffff")]),
    ]))
    elements.append(t)

    # 3. Data Quality
    elements.append(Paragraph("3. Data Quality", heading_style))
    elements.append(Paragraph(f"Health Score: <b>{health.get('health_score', 'N/A')}/100</b>", body_style))

    missing = health.get("missing", {})
    if missing:
        elements.append(Paragraph(f"Missing Values: {missing.get('total', 0)} ({missing.get('percentage', 0)}%)", body_style))

    dupes = health.get("duplicates", {})
    if dupes:
        elements.append(Paragraph(f"Duplicates: {dupes.get('count', 0)} ({dupes.get('percentage', 0)}%)", body_style))

    issues = health.get("issues", [])
    if issues:
        elements.append(Spacer(1, 4))
        elements.append(Paragraph("<b>Issues Detected:</b>", body_style))
        for issue in issues[:10]:
            severity = issue.get("severity", "info").upper()
            elements.append(Paragraph(f"- [{severity}] {issue.get('message', 'Unknown')}", bullet_style))

    # 4. Model Performance
    elements.append(Paragraph("4. Model Performance", heading_style))
    best = model_perf.get("best")
    if best:
        elements.append(Paragraph(f"Best Model: <b>{best['model']}</b> — {best['metric']}: {best['value']:.4f}", body_style))
    else:
        elements.append(Paragraph("No model performance data available.", body_style))

    experiments = model_perf.get("experiments", [])
    if experiments:
        elements.append(Spacer(1, 6))
        exp_data = [["Model", "Type", "Primary Metric"]]
        for exp in experiments[:5]:
            m = exp.get("metrics", {})
            metric_val = "N/A"
            for key in ["accuracy", "r2", "f1"]:
                if key in m:
                    metric_val = f"{key}: {m[key]:.4f}"
                    break
            exp_data.append([exp.get("model_type", "N/A"), exp.get("problem_type", "N/A"), metric_val])
        t2 = Table(exp_data, colWidths=[2.5 * inch, 1.5 * inch, 2.5 * inch])
        t2.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#16213e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#ffffff")),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#f8f9fa"), HexColor("#ffffff")]),
        ]))
        elements.append(t2)

    # 5. Risk Analysis
    elements.append(Paragraph("5. Risk Analysis", heading_style))
    risk_counts = risk.get("counts", {})
    total_risk = risk.get("total", 0)
    if total_risk > 0:
        risk_data = [
            ["Risk Level", "Count", "Percentage"],
            ["LOW", str(risk_counts.get("LOW", 0)), f"{risk_counts.get('LOW', 0)/total_risk:.0%}"],
            ["MEDIUM", str(risk_counts.get("MEDIUM", 0)), f"{risk_counts.get('MEDIUM', 0)/total_risk:.0%}"],
            ["HIGH", str(risk_counts.get("HIGH", 0)), f"{risk_counts.get('HIGH', 0)/total_risk:.0%}"],
            ["CRITICAL", str(risk_counts.get("CRITICAL", 0)), f"{risk_counts.get('CRITICAL', 0)/total_risk:.0%}"],
        ]
        t3 = Table(risk_data, colWidths=[2 * inch, 2 * inch, 2 * inch])
        t3.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#16213e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#ffffff")),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#f8f9fa"), HexColor("#ffffff")]),
        ]))
        elements.append(t3)
    else:
        elements.append(Paragraph("No risk assessment data available.", body_style))

    # 6. Top Drivers
    elements.append(Paragraph("6. Top Drivers", heading_style))
    if drivers:
        driver_data = [["Feature", "Importance"]]
        for d in drivers[:8]:
            driver_data.append([d["feature"], f"{d['importance']:.6f}"])
        t4 = Table(driver_data, colWidths=[3.5 * inch, 2.5 * inch])
        t4.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#16213e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#ffffff")),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#f8f9fa"), HexColor("#ffffff")]),
        ]))
        elements.append(t4)
    else:
        elements.append(Paragraph("No feature importance data available.", body_style))

    # 7. Recommendations
    elements.append(Paragraph("7. Recommendations", heading_style))
    if recs:
        for r in recs[:8]:
            priority = r.get("priority", "N/A")
            title = r.get("title", "")
            reason = r.get("reason", "")
            elements.append(Paragraph(f"<b>[{priority}]</b> {title}", body_style))
            elements.append(Paragraph(f"  {reason}", bullet_style))
    else:
        elements.append(Paragraph("No recommendations available.", body_style))

    # 8. Decision
    elements.append(Paragraph("8. Business Decision", heading_style))
    dec_status = decision.get("status", "N/A")
    elements.append(Paragraph(f"Status: <b>{dec_status}</b>", body_style))
    elements.append(Paragraph(decision.get("rationale", "No rationale available."), body_style))

    evidence = decision.get("evidence", {})
    if evidence:
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("<b>Supporting Evidence:</b>", body_style))
        for k, v in evidence.items():
            if v is not None:
                elements.append(Paragraph(f"- {k}: {v}", bullet_style))

    doc.build(elements)
    return filepath


def get_report_path(dataset_id: str, model_id: str = None) -> str | None:
    _ensure_reports_dir()
    # Match the exact sanitized dataset_id segment (not just a string prefix,
    # which would also match e.g. dataset_id "abc" against a report for
    # "abc123"), and sanitize the same way _safe_filename does.
    pattern = re.compile(
        rf"^datapilot_report_{re.escape(_safe_id(dataset_id))}_\d{{8}}_\d{{6}}\.pdf$"
    )
    for f in sorted(os.listdir(REPORTS_DIR), reverse=True):
        if pattern.match(f):
            return os.path.join(REPORTS_DIR, f)
    return None
