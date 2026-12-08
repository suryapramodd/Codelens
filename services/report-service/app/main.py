import json, os, re, uuid
from botocore.exceptions import ClientError
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from xml.sax.saxutils import escape

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

app = FastAPI(title="CodeLens Report Service", description="Generates downloadable JSON and PDF reports.", version="1.1.0")
REPORT_DIR = Path(os.getenv("REPORT_DIR", "/app/data/reports"))
REPORT_DIR.mkdir(parents=True, exist_ok=True)
S3_BUCKET = os.getenv("S3_BUCKET", "").strip()
S3_PREFIX = os.getenv("S3_PREFIX", "reports").strip("/") or "reports"
AWS_REGION = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "ap-south-1"
s3_client = None
if S3_BUCKET:
    import boto3
    s3_client = boto3.client("s3", region_name=AWS_REGION)
reports: dict[str, dict[str, Any]] = {}

class ReportRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=100)
    project_name: str = Field(min_length=1, max_length=255)
    results: dict[str, Any]
    include_findings: bool = True
    include_recommendations: bool = True

def d(value): return value if isinstance(value, dict) else {}
def l(value): return value if isinstance(value, list) else []
def now(): return datetime.now(timezone.utc).isoformat()
def safe_name(value): return (re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._") or "project")[:80]

def build_data(req, report_id):
    raw = req.results
    understanding, analyzer = d(raw.get("code_understanding")), d(raw.get("analyzer"))
    tests, ai = d(raw.get("test_runner")), d(raw.get("ai_recommendations"))
    test_result = d(tests.get("result"))
    findings = l(analyzer.get("findings")) if req.include_findings else []
    recs = l(ai.get("recommendations")) if req.include_recommendations else []
    return {
        "report_id": report_id, "job_id": req.job_id, "project_name": req.project_name,
        "generated_at": now(), "status": "completed",
        "project_overview": d(understanding.get("summary")),
        "static_analysis": {"summary": d(analyzer.get("summary")), "tools": d(analyzer.get("tools")),
                            "metrics": d(analyzer.get("metrics")), "findings": findings},
        "testing": {"summary": d(tests.get("summary")), "status": test_result.get("status", tests.get("status")),
                    "duration_seconds": test_result.get("duration_seconds"),
                    "coverage": test_result.get("coverage"), "test_files": l(tests.get("test_files")),
                    "output": test_result.get("output")},
        "ai_recommendations": {"source": ai.get("source"), "model": ai.get("model"),
                               "summary": ai.get("summary"), "recommendations": recs},
        "score": raw.get("score"), "score_explanation": raw.get("score_explanation"),
        "notes": [
            "This report summarizes results supplied by upstream CodeLens services.",
            "Static-analysis findings may include false positives.",
            "Coverage does not prove correctness.",
            "AI recommendations are advisory and should be reviewed.",
            "The project health score is calculated by the API Gateway from available analysis evidence."
        ]
    }

def txt(value):
    if value is None: return "Not provided"
    if isinstance(value, (dict, list)): value = json.dumps(value, ensure_ascii=False, default=str)
    return escape(str(value)).replace("\n", "<br/>")

def make_pdf(data, path):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=11))
    styles.add(ParagraphStyle(name="SectionX", parent=styles["Heading2"], textColor=colors.HexColor("#183B56"), spaceBefore=12))
    story = [
        Paragraph("CodeLens Analysis Report", styles["Title"]),
        Paragraph(txt(data["project_name"]), styles["Heading2"]),
        Paragraph(f"Report ID: {txt(data['report_id'])}<br/>Job ID: {txt(data['job_id'])}<br/>Generated: {txt(data['generated_at'])}", styles["Small"]),
        Spacer(1, 10)
    ]
    def section(title): story.append(Paragraph(title, styles["SectionX"]))
    section("1. Project Overview")
    overview = data["project_overview"]
    rows = [["Metric", "Value"]]
    for label, key in [("Python files","total_python_files"),("Parsed files","successfully_parsed"),
                       ("Syntax errors","syntax_error_count"),("Dependencies","dependency_count"),
                       ("Circular dependencies","circular_dependency_count")]:
        rows.append([label, str(overview.get(key, "Not provided"))])
    if data.get("score") is not None: rows.append(["Project score", str(data["score"])])
    table = Table(rows, colWidths=[70*mm, 90*mm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#183B56")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.4,colors.lightgrey),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F3F6F8")]),("PADDING",(0,0),(-1,-1),6)]))
    story.append(table)
    if data.get("score") is not None:
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"<b>CodeLens Project Health Score: {txt(data['score'])}/100</b>",
            styles["Heading3"],
        ))
        explanation = data.get("score_explanation") or {}
        deductions = explanation.get("deductions") or {}
        if deductions:
            story.append(Paragraph(
                "Score deductions — " + txt(deductions),
                styles["Small"],
            ))
        if explanation.get("note"):
            story.append(Paragraph(txt(explanation["note"]), styles["Small"]))

    analysis = data["static_analysis"]
    section("2. Static Analysis")
    story.append(Paragraph(txt(analysis["summary"]), styles["Small"]))
    story.append(Paragraph("Tool status and metrics", styles["Heading3"]))
    story.append(Paragraph(txt({"tools":analysis["tools"],"metrics":analysis["metrics"]}), styles["Small"]))
    story.append(Paragraph(f"Findings ({len(analysis['findings'])})", styles["Heading3"]))
    if analysis["findings"]:
        for i, item in enumerate(analysis["findings"][:200], 1):
            if not isinstance(item, dict): continue
            loc = str(item.get("file","unknown"))
            if item.get("line") is not None: loc += ":" + str(item["line"])
            block = f"<b>{i}. {escape(str(item.get('severity','unknown')).upper())} — {escape(str(item.get('tool','tool')))} / {escape(str(item.get('rule_id','rule')))}</b><br/>{txt(item.get('message'))}<br/><font color='#666666'>{escape(loc)}</font>"
            story.append(KeepTogether([Paragraph(block, styles["Small"]), Spacer(1,4)]))
    else: story.append(Paragraph("No findings supplied.", styles["Small"]))

    section("3. Test Results")
    story.append(Paragraph(txt({k:data["testing"].get(k) for k in ["summary","status","duration_seconds","coverage","test_files"]}), styles["Small"]))
    if data["testing"].get("output"):
        story.append(Paragraph("Test output excerpt", styles["Heading3"]))
        story.append(Paragraph(txt(str(data["testing"]["output"])[:5000]), styles["Small"]))

    section("4. AI Recommendations")
    story.append(Paragraph(txt(data["ai_recommendations"].get("summary")), styles["Small"]))
    for i, item in enumerate(data["ai_recommendations"]["recommendations"][:100], 1):
        if not isinstance(item, dict): continue
        block = f"<b>{i}. {escape(str(item.get('priority','normal')).upper())} — {escape(str(item.get('category','general')))}</b><br/><b>Finding:</b> {txt(item.get('finding'))}<br/><b>Recommendation:</b> {txt(item.get('recommendation'))}"
        story.append(KeepTogether([Paragraph(block, styles["Small"]), Spacer(1,4)]))

    section("5. Notes and Limitations")
    for note in data["notes"]: story.append(Paragraph("• " + txt(note), styles["Small"]))

    def footer(canvas, doc):
        canvas.saveState(); canvas.setFont("Helvetica",8); canvas.setFillColor(colors.grey)
        canvas.drawString(18*mm, 12*mm, "CodeLens — Automated Code Analysis Report")
        canvas.drawRightString(A4[0]-18*mm, 12*mm, f"Page {doc.page}"); canvas.restoreState()
    SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                      topMargin=18*mm, bottomMargin=20*mm).build(story, onFirstPage=footer, onLaterPages=footer)


def validate_report_id(report_id: str) -> str:
    try:
        return str(uuid.UUID(report_id))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(status_code=404, detail="Report not found.")


def report_s3_keys(report_id: str) -> dict[str, str]:
    report_id = validate_report_id(report_id)
    base = f"{S3_PREFIX}/{report_id}"
    return {
        "json": f"{base}/report.json",
        "pdf": f"{base}/report.pdf",
        "metadata": f"{base}/metadata.json",
    }


def s3_not_found(exc: ClientError) -> bool:
    code = str(exc.response.get("Error", {}).get("Code", ""))
    return code in {"NoSuchKey", "404", "NotFound"}


def read_s3_metadata(report_id: str) -> dict[str, Any]:
    if s3_client is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    keys = report_s3_keys(report_id)
    try:
        result = s3_client.get_object(Bucket=S3_BUCKET, Key=keys["metadata"])
        return json.loads(result["Body"].read().decode("utf-8"))
    except ClientError as exc:
        if s3_not_found(exc):
            raise HTTPException(status_code=404, detail="Report not found.")
        raise HTTPException(status_code=502, detail="Could not retrieve report metadata from S3.")


@app.get("/")
def root():
    return {
        "service": "report-service",
        "version": app.version,
        "formats": ["json", "pdf"],
        "storage": "s3" if S3_BUCKET else "local",
        "s3_configured": bool(S3_BUCKET),
    }


@app.get("/health")
def health():
    try:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        test = REPORT_DIR / ".healthcheck"
        test.write_text("ok", encoding="utf-8")
        test.unlink()
        return {
            "status": "healthy",
            "service": "report-service",
            "storage_writable": True,
            "storage_backend": "s3" if S3_BUCKET else "local",
            "s3_configured": bool(S3_BUCKET),
        }
    except Exception:
        return {
            "status": "degraded",
            "service": "report-service",
            "storage_writable": False,
            "storage_backend": "s3" if S3_BUCKET else "local",
            "s3_configured": bool(S3_BUCKET),
        }


@app.post("/reports", status_code=201)
def create_report(req: ReportRequest):
    rid = str(uuid.uuid4())
    data = build_data(req, rid)
    prefix = f"{safe_name(req.project_name)}-{rid}"
    jp, pp = REPORT_DIR / f"{prefix}.json", REPORT_DIR / f"{prefix}.pdf"

    response_data = {
        "report_id": rid,
        "job_id": req.job_id,
        "project_name": req.project_name,
        "generated_at": data["generated_at"],
        "formats": {
            "json": f"/reports/{rid}/download?format=json",
            "pdf": f"/reports/{rid}/download?format=pdf",
        },
        "summary": {
            "findings": len(data["static_analysis"]["findings"]),
            "recommendations": len(data["ai_recommendations"]["recommendations"]),
            "test_status": data["testing"]["status"],
            "score": data["score"],
        },
    }

    try:
        jp.write_text(
            json.dumps(data, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )
        make_pdf(data, pp)

        if S3_BUCKET:
            keys = report_s3_keys(rid)
            s3_client.upload_file(
                str(jp),
                S3_BUCKET,
                keys["json"],
                ExtraArgs={"ContentType": "application/json"},
            )
            s3_client.upload_file(
                str(pp),
                S3_BUCKET,
                keys["pdf"],
                ExtraArgs={"ContentType": "application/pdf"},
            )
            metadata = {
                **response_data,
                "storage": "s3",
                "objects": keys,
            }
            s3_client.put_object(
                Bucket=S3_BUCKET,
                Key=keys["metadata"],
                Body=json.dumps(metadata, ensure_ascii=False).encode("utf-8"),
                ContentType="application/json",
            )
        else:
            # Local development mode: preserve the existing local-file behavior.
            reports[rid] = {
                **response_data,
                "_json": str(jp),
                "_pdf": str(pp),
            }

    except PermissionError:
        jp.unlink(missing_ok=True)
        pp.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Report storage is not writable. Check mounted directory permissions.",
        )
    except ClientError as exc:
        jp.unlink(missing_ok=True)
        pp.unlink(missing_ok=True)
        raise HTTPException(
            status_code=502,
            detail="Could not save report to S3. Check the task role and bucket configuration.",
        )
    except Exception as exc:
        jp.unlink(missing_ok=True)
        pp.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate report: {str(exc)[:300]}",
        )
    finally:
        if S3_BUCKET:
            jp.unlink(missing_ok=True)
            pp.unlink(missing_ok=True)

    return response_data


@app.get("/reports/{report_id}")
def get_report(report_id: str):
    report_id = validate_report_id(report_id)
    if S3_BUCKET:
        metadata = read_s3_metadata(report_id)
        return {k: v for k, v in metadata.items() if k not in {"storage", "objects"}}

    rec = reports.get(report_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found in this service instance.")
    return {k: v for k, v in rec.items() if not k.startswith("_")}


@app.get("/reports/{report_id}/download")
def download_report(report_id: str, format: Literal["json", "pdf"] = "pdf"):
    report_id = validate_report_id(report_id)
    media_type = "application/pdf" if format == "pdf" else "application/json"
    filename_ext = "pdf" if format == "pdf" else "json"

    if S3_BUCKET:
        keys = report_s3_keys(report_id)
        try:
            result = s3_client.get_object(Bucket=S3_BUCKET, Key=keys[format])
            content = result["Body"].read()
        except ClientError as exc:
            if s3_not_found(exc):
                raise HTTPException(status_code=404, detail="Report file not found.")
            raise HTTPException(status_code=502, detail="Could not download report from S3.")
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="report-{report_id}.{filename_ext}"'},
        )

    rec = reports.get(report_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found in this service instance.")
    path = Path(rec["_pdf"] if format == "pdf" else rec["_json"])
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Report file is missing.")
    return FileResponse(path, media_type=media_type, filename=path.name)
