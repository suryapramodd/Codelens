import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile

app = FastAPI(
    title="CodeLens Test Runner Service",
    description="Discovers and runs pytest tests with execution limits. Local execution is disabled unless explicitly enabled.",
    version="1.0.0",
)

MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 1000
MAX_PYTHON_FILES = 300
MAX_SINGLE_FILE_BYTES = 2 * 1024 * 1024
MAX_TEST_RUNTIME_SECONDS = 15
MAX_OUTPUT_CHARS = 20000


def safe_archive_path(name: str) -> bool:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or normalized.startswith("/") or path.is_absolute():
        return False
    if any(part in ("", ".", "..") for part in path.parts):
        return False
    if ":" in path.parts[0]:
        return False
    return True


def is_test_file(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    return name.startswith("test_") or name.endswith("_test.py")


def kill_process_tree(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                capture_output=True,
                timeout=3,
                check=False,
            )
        else:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass


def execute_pytest(project_dir: Path, test_paths: list[str]) -> dict[str, Any]:
    command = [
        sys.executable, "-I", "-m", "pytest",
        # Plugin auto-loading is disabled for safety; load only the trusted
        # coverage plugin explicitly so --cov options are recognized.
        "-p", "pytest_cov.plugin",
        "-q", "-r", "a",
        "--disable-warnings",
        "--maxfail=20",
        "--tb=short",
        "--no-header",
        "--override-ini", "addopts=",
        "--cov=.",
        "--cov-report=json:coverage.json",
        "--cov-report=term",
        *test_paths,
    ]

    start = time.monotonic()
    popen_kwargs: dict[str, Any] = {
        "cwd": str(project_dir),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "env": {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "HOME": str(project_dir),
            "TMPDIR": str(project_dir),
        },
    }
    if os.name != "nt":
        popen_kwargs["start_new_session"] = True

    process = subprocess.Popen(command, **popen_kwargs)
    timed_out = False
    try:
        output, _ = process.communicate(timeout=MAX_TEST_RUNTIME_SECONDS)
    except subprocess.TimeoutExpired:
        timed_out = True
        kill_process_tree(process)
        try:
            output, _ = process.communicate(timeout=3)
        except Exception:
            output = ""
    duration = round(time.monotonic() - start, 3)

    output = (output or "")[-MAX_OUTPUT_CHARS:]
    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0, "xfailed": 0, "xpassed": 0}
    # Parse pytest's final summary line, e.g. "2 failed, 1 passed in 0.04s".
    for line in output.splitlines():
        lower = line.lower().strip()
        if " in " not in lower:
            continue
        if not any(token in lower for token in ("passed", "failed", "error", "skipped", "xfailed", "xpassed")):
            continue
        for key in counts:
            import re
            match = re.search(rf"(\d+)\s+{key}", lower)
            if match:
                counts[key] = int(match.group(1))

    coverage = None
    coverage_file = project_dir / "coverage.json"
    if coverage_file.exists():
        try:
            coverage_data = json.loads(coverage_file.read_text(encoding="utf-8"))
            totals = coverage_data.get("totals", {})
            coverage = {
                "covered_lines": totals.get("covered_lines"),
                "total_lines": totals.get("num_statements"),
                "percent": totals.get("percent_covered"),
            }
        except Exception:
            coverage = None

    if timed_out:
        status = "timeout"
    elif process.returncode == 0:
        status = "passed"
    elif process.returncode == 1:
        status = "completed_with_failures"
    else:
        status = "error"

    return {
        "status": status,
        "exit_code": process.returncode,
        "duration_seconds": duration,
        "counts": counts,
        "coverage": coverage,
        "output": output,
        "timed_out": timed_out,
    }


@app.get("/")
def root():
    enabled = os.getenv("CODELENS_ENABLE_UNSAFE_LOCAL_EXECUTION", "false").lower() == "true"
    return {
        "service": "test-runner",
        "version": app.version,
        "execution_enabled": enabled,
        "execution_mode": "local_demo_subprocess" if enabled else "disabled",
        "warning": "Do not enable this mode for untrusted public uploads. Use a dedicated isolated sandbox task/container with no network and strict resource limits.",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "test-runner"}


@app.post("/run-tests")
async def run_tests(file: UploadFile = File(...)):
    enabled = os.getenv("CODELENS_ENABLE_UNSAFE_LOCAL_EXECUTION", "false").lower() == "true"
    if not enabled:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Test execution is disabled by default.",
                "reason": "Running uploaded code inside the API service container is not a secure sandbox.",
                "local_demo": "Set CODELENS_ENABLE_UNSAFE_LOCAL_EXECUTION=true only for trusted sample projects during local development.",
            },
        )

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
    if sum(info.file_size for info in infos) > MAX_UNCOMPRESSED_BYTES:
        raise HTTPException(status_code=413, detail="Uncompressed ZIP size exceeds 50 MB.")

    python_infos = []
    for info in infos:
        if info.is_dir():
            continue
        if not safe_archive_path(info.filename):
            raise HTTPException(status_code=400, detail=f"Unsafe ZIP path: {info.filename}")
        mode = (info.external_attr >> 16) & 0xFFFF
        if (mode & 0o170000) == 0o120000:
            raise HTTPException(status_code=400, detail="ZIP symbolic links are not allowed.")
        if info.filename.lower().endswith(".py"):
            python_infos.append(info)

    if not python_infos:
        raise HTTPException(status_code=400, detail="No Python files were found in the ZIP.")
    if len(python_infos) > MAX_PYTHON_FILES:
        raise HTTPException(status_code=413, detail="ZIP contains more than 300 Python files.")

    test_names = [info.filename for info in python_infos if is_test_file(info.filename)]
    if not test_names:
        return {
            "project": file.filename,
            "status": "no_tests_found",
            "summary": {"total_python_files": len(python_infos), "test_files_found": 0},
            "message": "No files matching test_*.py or *_test.py were found.",
            "code_execution": False,
        }

    with tempfile.TemporaryDirectory(prefix="codelens-test-runner-") as temp_dir:
        project_dir = Path(temp_dir)
        for info in python_infos:
            destination = project_dir.joinpath(*PurePosixPath(info.filename.replace("\\", "/")).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            content = archive.read(info)
            if len(content) > MAX_SINGLE_FILE_BYTES:
                raise HTTPException(status_code=413, detail=f"Python file too large: {info.filename}")
            destination.write_bytes(content)

        # Use only the test files discovered in the uploaded archive.
        result = execute_pytest(project_dir, test_names)
        return {
            "project": file.filename,
            "code_execution": True,
            "execution_mode": "local_demo_subprocess",
            "security_warning": "This local demo executes uploaded code in the service container. Do not expose it to untrusted users.",
            "summary": {
                "total_python_files": len(python_infos),
                "test_files_found": len(test_names),
                **result["counts"],
            },
            "test_files": test_names,
            "result": result,
            "notes": [
                "Test execution is enabled only by explicit local-demo configuration.",
                "Python tests execute project code; this is not a hardened sandbox.",
                "Coverage can be incomplete when tests spawn subprocesses or use unusual import layouts.",
            ],
        }
