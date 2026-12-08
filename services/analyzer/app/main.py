import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import PurePosixPath
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile

app = FastAPI(
    title="CodeLens Analyzer Service",
    description="Deterministic static analysis using Ruff, Bandit, Radon and Pylint. Uploaded code is never executed.",
    version="1.0.0",
)

MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 1000
MAX_PYTHON_FILES = 300
TOOL_TIMEOUT_SECONDS = 35


def safe_archive_path(name: str) -> bool:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or normalized.startswith("/") or path.is_absolute():
        return False
    if any(part in ("", ".", "..") for part in path.parts):
        return False
    if len(path.parts) > 0 and ":" in path.parts[0]:
        return False
    return True


def run_tool(command: list[str], cwd: str) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=TOOL_TIMEOUT_SECONDS,
            env={
                **os.environ,
                "PYTHONNOUSERSITE": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": "",
            },
            check=False,
        )
        return {
            "ok": completed.returncode in (0, 1) or bool(completed.stdout.strip()),
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "error": None,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "returncode": None, "stdout": "", "stderr": "", "error": "Timed out"}
    except Exception as exc:
        return {"ok": False, "returncode": None, "stdout": "", "stderr": "", "error": str(exc)}


def add_finding(
    findings: list[dict[str, Any]],
    tool: str,
    rule_id: str,
    severity: str,
    message: str,
    filename: str,
    line: int | None = None,
    column: int | None = None,
    confidence: str | None = None,
    category: str | None = None,
) -> None:
    findings.append({
        "tool": tool,
        "rule_id": rule_id or "unknown",
        "severity": severity.lower(),
        "message": message,
        "file": filename.replace("\\", "/"),
        "line": line,
        "column": column,
        "confidence": confidence,
        "category": category or "code_quality",
    })


def parse_ruff(result: dict[str, Any], findings: list[dict[str, Any]]) -> dict[str, Any]:
    if not result["ok"]:
        return {"status": "error", "error": result["error"] or result["stderr"][:500]}
    try:
        rows = json.loads(result["stdout"] or "[]")
        for item in rows:
            code = item.get("code") or "RUFF"
            # Ruff rules are static diagnostics; severity is normalized for the UI.
            severity = "high" if code.startswith(("S", "B")) else "medium"
            location = item.get("location") or {}
            add_finding(findings, "ruff", code, severity, item.get("message", "Ruff finding"),
                        item.get("filename", ""), location.get("row"), location.get("column"),
                        category="security" if code.startswith(("S", "B")) else "code_quality")
        return {"status": "completed", "finding_count": len(rows)}
    except Exception as exc:
        return {"status": "error", "error": f"Could not parse Ruff output: {exc}"}


def parse_bandit(result: dict[str, Any], findings: list[dict[str, Any]]) -> dict[str, Any]:
    if not result["ok"]:
        return {"status": "error", "error": result["error"] or result["stderr"][:500]}
    try:
        data = json.loads(result["stdout"] or "{}")
        rows = data.get("results", [])
        for item in rows:
            severity = (item.get("issue_severity") or "LOW").lower()
            add_finding(findings, "bandit", item.get("test_id", "BANDIT"), severity,
                        item.get("issue_text", "Potential security issue"),
                        item.get("filename", ""), item.get("line_number"),
                        confidence=(item.get("issue_confidence") or "").lower(),
                        category="security")
        return {"status": "completed", "finding_count": len(rows)}
    except Exception as exc:
        return {"status": "error", "error": f"Could not parse Bandit output: {exc}"}


def parse_pylint(result: dict[str, Any], findings: list[dict[str, Any]]) -> dict[str, Any]:
    if not result["ok"]:
        return {"status": "error", "error": result["error"] or result["stderr"][:500]}
    try:
        rows = json.loads(result["stdout"] or "[]")
        for item in rows:
            kind = (item.get("type") or "convention").lower()
            severity = {
                "fatal": "critical", "error": "high", "warning": "medium",
                "refactor": "low", "convention": "low", "info": "info",
            }.get(kind, "low")
            add_finding(findings, "pylint", item.get("message-id") or item.get("symbol", "PYLINT"),
                        severity, item.get("message", "Pylint finding"),
                        item.get("path", item.get("module", "")), item.get("line"),
                        item.get("column"), category="code_quality")
        return {"status": "completed", "finding_count": len(rows)}
    except Exception as exc:
        return {"status": "error", "error": f"Could not parse Pylint output: {exc}"}


def parse_radon(cc_result: dict[str, Any], mi_result: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    metrics: dict[str, Any] = {"complexity": [], "maintainability": []}
    status = {"radon_cc": "error", "radon_mi": "error"}
    if cc_result["ok"]:
        try:
            data = json.loads(cc_result["stdout"] or "{}")
            for filename, blocks in data.items():
                for block in blocks:
                    metrics["complexity"].append({
                        "file": filename.replace("\\", "/"),
                        "name": block.get("name"),
                        "type": block.get("type"),
                        "line": block.get("lineno"),
                        "complexity": block.get("complexity"),
                        "rank": block.get("rank"),
                    })
            status["radon_cc"] = "completed"
        except Exception:
            status["radon_cc"] = "parse_error"
    if mi_result["ok"]:
        try:
            data = json.loads(mi_result["stdout"] or "{}")
            for filename, values in data.items():
                metrics["maintainability"].append({
                    "file": filename.replace("\\", "/"),
                    "maintainability_index": values.get("mi"),
                    "rank": values.get("rank"),
                })
            status["radon_mi"] = "completed"
        except Exception:
            status["radon_mi"] = "parse_error"
    return metrics, status


@app.get("/")
def root():
    return {"service": "analyzer", "version": app.version, "description": "Static code analysis; uploaded code is not executed."}


@app.get("/health")
def health():
    return {"status": "healthy", "service": "analyzer"}


@app.post("/analyze")
async def analyze_project(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Upload a ZIP file.")
    archive_bytes = await file.read(MAX_ARCHIVE_BYTES + 1)
    if len(archive_bytes) > MAX_ARCHIVE_BYTES:
        raise HTTPException(status_code=413, detail="ZIP exceeds the 20 MB upload limit.")
    if not archive_bytes:
        raise HTTPException(status_code=400, detail="The uploaded ZIP is empty.")

    try:
        archive = zipfile.ZipFile(io.BytesIO(archive_bytes))
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid or corrupted ZIP archive.")

    infos = archive.infolist()
    if len(infos) > MAX_ARCHIVE_ENTRIES:
        raise HTTPException(status_code=413, detail="ZIP contains too many entries.")

    total_uncompressed = sum(info.file_size for info in infos)
    if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
        raise HTTPException(status_code=413, detail="Uncompressed ZIP size exceeds 50 MB.")

    python_entries = []
    for info in infos:
        if info.is_dir():
            continue
        if not safe_archive_path(info.filename):
            raise HTTPException(status_code=400, detail=f"Unsafe ZIP path: {info.filename}")
        # Reject Unix symbolic links.
        mode = (info.external_attr >> 16) & 0xFFFF
        if (mode & 0o170000) == 0o120000:
            raise HTTPException(status_code=400, detail="ZIP symbolic links are not allowed.")
        if info.filename.lower().endswith(".py"):
            python_entries.append(info)

    if not python_entries:
        raise HTTPException(status_code=400, detail="No Python (.py) files were found in the ZIP.")
    if len(python_entries) > MAX_PYTHON_FILES:
        raise HTTPException(status_code=413, detail="ZIP contains more than 300 Python files.")

    findings: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="codelens-analyzer-") as temp_dir:
        root_dir = Path(temp_dir)
        extracted_files = []
        for index, info in enumerate(python_entries):
            destination = root_dir.joinpath(*PurePosixPath(info.filename.replace("\\", "/")).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                content = archive.read(info)
            except Exception:
                raise HTTPException(status_code=400, detail=f"Could not read {info.filename}")
            if len(content) > 2 * 1024 * 1024:
                raise HTTPException(status_code=413, detail=f"Python file too large: {info.filename}")
            destination.write_bytes(content)
            extracted_files.append(destination)

        # Only Python source files are extracted. Uploaded configs/plugins are ignored.
        (root_dir / "empty-pylintrc").write_text("", encoding="utf-8")
        rel_files = [str(path.relative_to(root_dir)).replace("\\", "/") for path in extracted_files]

        ruff = run_tool([sys.executable, "-m", "ruff", "check", "--output-format", "json", str(root_dir)], temp_dir)
        bandit = run_tool([sys.executable, "-m", "bandit", "-r", str(root_dir), "-f", "json", "-q"], temp_dir)
        pylint = run_tool([
            sys.executable, "-m", "pylint", "--output-format=json", "--score=n",
            "--reports=n", "--jobs=1", "--persistent=n",
            f"--rcfile={root_dir / 'empty-pylintrc'}",
            *[str(path) for path in extracted_files],
        ], temp_dir)
        radon_cc = run_tool([sys.executable, "-m", "radon", "cc", "-j", str(root_dir)], temp_dir)
        radon_mi = run_tool([sys.executable, "-m", "radon", "mi", "-j", str(root_dir)], temp_dir)

        tool_status = {
            "ruff": parse_ruff(ruff, findings),
            "bandit": parse_bandit(bandit, findings),
            "pylint": parse_pylint(pylint, findings),
        }
        metrics, radon_status = parse_radon(radon_cc, radon_mi)
        tool_status.update(radon_status)

        # Convert absolute temp paths returned by tools to archive-relative paths.
        for finding in findings:
            raw_path = finding["file"]
            try:
                p = Path(raw_path)
                if p.is_absolute():
                    finding["file"] = p.relative_to(root_dir).as_posix()
            except Exception:
                pass

        counts = Counter(item["severity"] for item in findings)
        findings.sort(key=lambda item: (
            {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}.get(item["severity"], 5),
            item["file"], item["line"] or 0
        ))

        return {
            "project": file.filename,
            "analysis_type": "static_analysis",
            "code_execution": False,
            "summary": {
                "total_python_files": len(extracted_files),
                "total_findings": len(findings),
                "critical": counts.get("critical", 0),
                "high": counts.get("high", 0),
                "medium": counts.get("medium", 0),
                "low": counts.get("low", 0),
                "info": counts.get("info", 0),
            },
            "tools": tool_status,
            "metrics": metrics,
            "findings": findings,
            "notes": [
                "Findings are static-analysis results and may include false positives.",
                "Uploaded Python code was not executed.",
                "Only .py files were extracted; uploaded tool configuration and plugin files were ignored.",
                "This service does not calculate the final project score.",
            ],
        }
