import json
import os
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="CodeLens AI Recommendation Service",
    description="Produces grounded explanations and improvement suggestions from CodeLens analysis and test results.",
    version="1.0.0",
)

BEDROCK_REGION = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "").strip()
MAX_FINDINGS = 150
MAX_OUTPUT_CHARS = 12000


class RecommendationRequest(BaseModel):
    project: str = "Uploaded project"
    analyzer_result: dict[str, Any] = Field(default_factory=dict)
    test_result: dict[str, Any] = Field(default_factory=dict)
    additional_context: str | None = None


def get_findings(analyzer: dict[str, Any]) -> list[dict[str, Any]]:
    rows = analyzer.get("findings", [])
    if not isinstance(rows, list):
        return []
    return [row for row in rows[:MAX_FINDINGS] if isinstance(row, dict)]


def local_recommendations(request: RecommendationRequest) -> dict[str, Any]:
    analyzer = request.analyzer_result or {}
    test_result = request.test_result or {}
    findings = get_findings(analyzer)
    summary = analyzer.get("summary", {}) if isinstance(analyzer.get("summary"), dict) else {}
    test_summary = test_result.get("summary", {}) if isinstance(test_result.get("summary"), dict) else {}
    test_details = test_result.get("result", {}) if isinstance(test_result.get("result"), dict) else {}

    recommendations = []
    seen = set()

    for finding in findings:
        tool = str(finding.get("tool", "static analyzer"))
        rule = str(finding.get("rule_id", "finding"))
        message = str(finding.get("message", "A static-analysis finding was reported."))
        filename = str(finding.get("file", "unknown file"))
        line = finding.get("line")
        severity = str(finding.get("severity", "low")).lower()
        key = (tool, rule, filename, line)
        if key in seen:
            continue
        seen.add(key)

        if rule == "E0401" and "pytest" in message.lower():
            action = "Check whether pytest is declared in the project's development/test dependencies. The analyzer container may not have project-specific dependencies installed."
        elif rule == "B101":
            action = "Review whether this assert is part of a test. Assertions in production code can be removed when Python runs with optimization enabled; use explicit validation where required."
        elif rule == "I001":
            action = "Sort and format the import block. Consider running Ruff's formatter or applying its safe import fixes after reviewing the diff."
        elif "docstring" in message.lower():
            action = "Add a concise docstring describing the module, function, or method's purpose, inputs, and return value."
        else:
            action = "Review the reported location and confirm whether the finding applies. Make a focused change, then rerun static analysis and tests."

        recommendations.append({
            "priority": "high" if severity in ("critical", "high") else "normal",
            "category": str(finding.get("category", "code_quality")),
            "source": f"{tool}:{rule}",
            "location": {"file": filename, "line": line},
            "finding": message,
            "recommendation": action,
        })

    failed = int(test_summary.get("failed", test_details.get("counts", {}).get("failed", 0)) or 0)
    passed = int(test_summary.get("passed", test_details.get("counts", {}).get("passed", 0)) or 0)
    test_status = test_details.get("status", test_result.get("status", "unknown"))

    if failed > 0:
        output = str(test_details.get("output", ""))
        failure_excerpt = ""
        for line in output.splitlines():
            if "E   " in line or "FAILED " in line:
                failure_excerpt = line.strip()[:350]
                break
        recommendations.insert(0, {
            "priority": "high",
            "category": "testing",
            "source": "test_runner",
            "location": None,
            "finding": f"The test run reports {failed} failed test(s) and {passed} passed test(s).",
            "recommendation": (
                f"Investigate the failing assertion and compare expected versus actual behavior. "
                f"Observed failure detail: {failure_excerpt}"
                if failure_excerpt else
                "Inspect the pytest failure output, correct the underlying behavior or test expectation, and rerun the test suite."
            ),
        })
    elif test_status == "passed":
        recommendations.append({
            "priority": "normal",
            "category": "testing",
            "source": "test_runner",
            "location": None,
            "finding": f"The test runner reports {passed} passed test(s) and no failures.",
            "recommendation": "Keep the tests in the regular validation workflow and add cases for important edge conditions not represented in the current test suite.",
        })

    if not findings and failed == 0:
        recommendations.append({
            "priority": "normal",
            "category": "general",
            "source": "CodeLens",
            "location": None,
            "finding": "No analyzer findings or test failures were supplied in the request.",
            "recommendation": "Run Code Understanding, static analysis, and the test runner first. This service only explains evidence provided by those services.",
        })

    high_count = sum(1 for item in recommendations if item["priority"] == "high")
    overview = (
        f"Generated {len(recommendations)} recommendation(s) from "
        f"{len(findings)} supplied static-analysis finding(s) and "
        f"{failed} reported test failure(s)."
    )
    if summary:
        overview += f" Analyzer summary reports {summary.get('total_findings', len(findings))} total finding(s)."

    return {
        "project": request.project,
        "source": "local_fallback",
        "model": None,
        "summary": overview,
        "recommendation_count": len(recommendations),
        "high_priority_count": high_count,
        "recommendations": recommendations,
        "limitations": [
            "Local fallback uses fixed rules and does not perform generative reasoning.",
            "Recommendations are based only on the analyzer and test-runner data supplied in this request.",
            "No source code is modified automatically.",
        ],
    }


def bedrock_recommendations(request: RecommendationRequest, fallback: dict[str, Any]) -> dict[str, Any]:
    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError:
        raise HTTPException(status_code=503, detail="boto3 is not installed. Rebuild the AI Recommendation service.")

    if not BEDROCK_MODEL_ID:
        return fallback

    evidence = {
        "project": request.project,
        "analyzer_summary": request.analyzer_result.get("summary", {}),
        "findings": get_findings(request.analyzer_result),
        "metrics": request.analyzer_result.get("metrics", {}),
        "test_summary": request.test_result.get("summary", {}),
        "test_result": request.test_result.get("result", {}),
        "additional_context": request.additional_context,
    }
    system_prompt = (
        "You are CodeLens, a careful Python code review assistant. "
        "Use only the evidence in the user message. Never invent files, lines, findings, test results, "
        "or vulnerabilities. Distinguish confirmed tool output from hypotheses. "
        "Prioritize actionable recommendations. Do not claim that code was fixed or tests passed unless the evidence says so. "
        "Do not execute code. Return valid JSON only, with this shape: "
        '{"summary":"short overview","recommendations":[{"priority":"high|normal|low",'
        '"category":"security|testing|code_quality|maintainability|general",'
        '"source":"tool/rule or test_runner","location":{"file":"path or null","line":1},'
        '"finding":"evidence-based finding","recommendation":"specific next action"}]}. '
        "If there is insufficient evidence, say so in the summary and recommendations."
    )
    user_prompt = (
        "Review the following CodeLens evidence and produce concise, prioritized recommendations. "
        "Do not reproduce the entire input.\n\n"
        + json.dumps(evidence, ensure_ascii=False, default=str)[:MAX_OUTPUT_CHARS]
    )

    try:
        client = boto3.client("bedrock-runtime", region_name=BEDROCK_REGION)
        response = client.converse(
            modelId=BEDROCK_MODEL_ID,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": user_prompt}]}],
            inferenceConfig={"maxTokens": 1800, "temperature": 0.2},
        )
        content = response.get("output", {}).get("message", {}).get("content", [])
        text = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Model response did not contain a JSON object.")
        parsed = json.loads(text[start:end + 1])
        recommendations = parsed.get("recommendations", [])
        if not isinstance(recommendations, list):
            raise ValueError("Model returned an invalid recommendations field.")
        recommendations = [item for item in recommendations if isinstance(item, dict)][:50]
        return {
            "project": request.project,
            "source": "amazon_bedrock",
            "model": BEDROCK_MODEL_ID,
            "summary": str(parsed.get("summary", "Recommendations generated from supplied CodeLens evidence.")),
            "recommendation_count": len(recommendations),
            "high_priority_count": sum(1 for item in recommendations if item.get("priority") == "high"),
            "recommendations": recommendations,
            "limitations": [
                "AI recommendations are advisory and may be incorrect; verify before applying changes.",
                "Recommendations are grounded in the supplied CodeLens evidence, which may be incomplete.",
                "No source code is modified automatically.",
            ],
        }
    except (BotoCoreError, ClientError) as exc:
        # Return deterministic recommendations rather than losing the whole workflow.
        fallback["bedrock_error"] = str(exc)[:500]
        fallback["bedrock_model_configured"] = True
        return fallback
    except Exception as exc:
        fallback["bedrock_error"] = str(exc)[:500]
        fallback["bedrock_model_configured"] = True
        return fallback


@app.get("/")
def root():
    return {
        "service": "ai-recommendation",
        "version": app.version,
        "bedrock_configured": bool(BEDROCK_MODEL_ID),
        "region": BEDROCK_REGION,
        "mode": "amazon_bedrock_with_local_fallback" if BEDROCK_MODEL_ID else "local_fallback",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "ai-recommendation"}


@app.post("/recommend")
def recommend(request: RecommendationRequest):
    fallback = local_recommendations(request)
    if not BEDROCK_MODEL_ID:
        return fallback
    return bedrock_recommendations(request, fallback)
