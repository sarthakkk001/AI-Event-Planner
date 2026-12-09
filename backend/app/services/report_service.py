import csv
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import AIAgentRun, Event


def build_event_report_json(event: Event) -> dict:
    categories = [c.to_dict() for c in event.budget_categories]
    items = [i.to_dict() for i in event.budget_items]
    expenses = [e.to_dict() for e in event.actual_expenses]
    tasks = [t.to_dict() for t in event.tasks]
    risks = [r.to_dict() for r in event.risks]
    schedules = [s.to_dict() for s in event.schedules]
    latest_run = AIAgentRun.query.get(event.latest_ai_run_id) if event.latest_ai_run_id else None

    total_budget = float(event.total_budget or 0)
    total_allocated = sum(c["allocated_amount"] for c in categories)
    total_estimated = sum(i["estimated_cost"] for i in items)
    total_actual = sum(e["amount"] for e in expenses)

    completed_tasks = sum(1 for t in tasks if t["status"] == "completed")
    completion_pct = round((completed_tasks / len(tasks)) * 100, 1) if tasks else 0.0

    return {
        "event": event.to_dict(include_details=True),
        "executive_summary": {
            "event_name": event.name,
            "organization_id": event.organization_id,
            "status": event.status,
            "ai_verification_status": event.ai_verification_status,
            "completion_percentage": completion_pct,
            "total_tasks": len(tasks),
            "completed_tasks": completed_tasks,
            "schedule_blocks": len(schedules),
            "open_risks": sum(1 for r in risks if r["status"] == "open"),
            "critical_or_high_risks": sum(
                1 for r in risks if r["severity"] in ("critical", "high") and r["status"] == "open"
            ),
            "financials": {
                "currency": event.currency,
                "total_budget": total_budget,
                "total_allocated": round(total_allocated, 2),
                "total_estimated": round(total_estimated, 2),
                "total_actual_spent": round(total_actual, 2),
                "remaining_budget": round(total_budget - total_actual, 2),
            },
            "ai_summary": latest_run.summary if latest_run else None,
        },
        "budget_categories": categories,
        "risk_assessments": risks,
        "tasks_summary": {
            "by_status": {
                s: sum(1 for t in tasks if t["status"] == s)
                for s in ("pending", "in_progress", "blocked", "completed")
            },
            "by_priority": {
                p: sum(1 for t in tasks if t["priority"] == p)
                for p in ("low", "medium", "high", "critical")
            },
        },
    }


def export_budget_csv(event: Event) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Category",
            "Item Name",
            "Quantity",
            "Unit Cost",
            "Estimated Cost",
            "Actual Spent",
            "Status",
            "Cost Optimization Note",
        ]
    )
    for item in event.budget_items:
        d = item.to_dict()
        writer.writerow(
            [
                d["category_name"] or "",
                d["name"],
                d["quantity"],
                d["unit_cost"],
                d["estimated_cost"],
                d["actual_spent"],
                d["status"],
                d["cost_optimization_note"] or "",
            ]
        )
    return output.getvalue()


def export_tasks_csv(event: Event) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["ID", "Title", "Status", "Priority", "Due Date", "Owner Role", "Assignees", "Milestone"]
    )
    for task in event.tasks:
        d = task.to_dict()
        assignees = ", ".join(a["user_name"] or "" for a in d["assignees"])
        writer.writerow(
            [
                d["id"],
                d["title"],
                d["status"],
                d["priority"],
                d["due_date"] or "",
                d["owner_role"] or "",
                assignees,
                "Yes" if d["is_milestone"] else "No",
            ]
        )
    return output.getvalue()


def export_event_pdf(event: Event, mode: str = "full") -> bytes:
    """Generate a formatted enterprise PDF (full plan or risk report) using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "H2Custom",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1E40AF"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = styles["BodyText"]
    story = []

    report_label = "AI Risk Assessment Report" if mode == "risk" else "Enterprise Event Execution Plan"
    story.append(Paragraph(f"THE AGENT TRIO — {escape(report_label)}", title_style))
    story.append(
        Paragraph(
            f"<b>Event:</b> {escape(event.name)} &nbsp;|&nbsp; "
            f"<b>Type:</b> {escape(event.event_type)} &nbsp;|&nbsp; "
            f"<b>Date:</b> {event.event_date.isoformat() if event.event_date else 'TBD'} &nbsp;|&nbsp; "
            f"<b>Status:</b> {escape(event.status.upper())}",
            body,
        )
    )
    story.append(
        Paragraph(
            f"<b>Location:</b> {escape(event.location)} &nbsp;|&nbsp; "
            f"<b>Expected Guests:</b> {event.expected_guests} &nbsp;|&nbsp; "
            f"<b>Total Budget:</b> {escape(event.currency)} {float(event.total_budget or 0):,.2f}",
            body,
        )
    )
    story.append(Spacer(1, 12))

    report = build_event_report_json(event)
    exec_sum = report["executive_summary"]
    fin = exec_sum["financials"]

    story.append(Paragraph("Executive & Financial Summary", h2_style))
    summary_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "AI Verification",
            event.ai_verification_status,
            "Total Budget",
            f"{fin['currency']} {fin['total_budget']:,.2f}",
        ],
        [
            "Task Completion",
            f"{exec_sum['completion_percentage']}% ({exec_sum['completed_tasks']}/{exec_sum['total_tasks']})",
            "Actual Spent",
            f"{fin['currency']} {fin['total_actual_spent']:,.2f}",
        ],
        [
            "Open Risks",
            str(exec_sum["open_risks"]),
            "Remaining Funds",
            f"{fin['currency']} {fin['remaining_budget']:,.2f}",
        ],
    ]
    t = Table(summary_rows, colWidths=[1.5 * inch, 2.0 * inch, 1.5 * inch, 2.0 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t)

    if mode != "risk" and event.schedules:
        story.append(Paragraph("Day-Of Master Schedule", h2_style))
        sched_rows = [["Time", "Phase", "Session / Activity", "Owner"]]
        for s in event.schedules[:15]:
            sched_rows.append(
                [
                    f"{s.start_time} - {s.end_time}",
                    s.phase,
                    s.title[:55],
                    s.owner_role or "-",
                ]
            )
        st = Table(sched_rows, colWidths=[1.2 * inch, 1.1 * inch, 3.2 * inch, 1.5 * inch])
        st.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(st)

    if mode != "risk" and event.budget_categories:
        story.append(Paragraph("Budget Allocation Breakdown", h2_style))
        b_rows = [["Category", "Allocated", "Estimated", "Actual Spent", "Status"]]
        for c in event.budget_categories:
            cd = c.to_dict()
            b_rows.append(
                [
                    cd["name"],
                    f"{fin['currency']} {cd['allocated_amount']:,.2f}",
                    f"{fin['currency']} {cd['estimated_total']:,.2f}",
                    f"{fin['currency']} {cd['actual_spent']:,.2f}",
                    "OVER" if cd["over_budget"] else "On Track",
                ]
            )
        bt = Table(b_rows, colWidths=[2.1 * inch, 1.2 * inch, 1.2 * inch, 1.3 * inch, 1.2 * inch])
        bt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(bt)

    story.append(Paragraph("Devil's Advocate Risk Assessment", h2_style))
    if event.risks:
        r_rows = [["Severity", "Category", "Risk & Recommended Mitigation", "Status"]]
        for r in event.risks:
            r_rows.append(
                [
                    r.severity.upper(),
                    r.category,
                    f"{r.title}: {r.recommended_correction or r.description}"[:140],
                    r.status.upper(),
                ]
            )
        rt = Table(r_rows, colWidths=[0.9 * inch, 1.0 * inch, 4.1 * inch, 1.0 * inch])
        rt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7C2D12")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(rt)
    else:
        story.append(Paragraph("No open risk assessments recorded for this event.", body))

    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "<i>Disclaimer: AI-generated recommendations require human operational sign-off and local safety verification prior to execution.</i>",
            body,
        )
    )
    doc.build(story)
    return buffer.getvalue()
