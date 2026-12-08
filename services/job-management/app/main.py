
import asyncio
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Literal
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field


app = FastAPI(
    title="CodeLens Job Management Service",
    description="Creates and tracks CodeLens analysis jobs using local or DynamoDB storage.",
    version="2.0.0",
)

JobStatus = Literal["queued", "processing", "completed", "failed"]

MAX_RESULT_BYTES = 2_000_000

# AWS configuration. Leave DYNAMODB_TABLE unset for local development.
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
DYNAMODB_TABLE_NAME = os.getenv("DYNAMODB_TABLE")

dynamodb_table = None

if DYNAMODB_TABLE_NAME:
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    dynamodb_table = dynamodb.Table(DYNAMODB_TABLE_NAME)

# Local development storage.
jobs: dict[str, dict[str, Any]] = {}
jobs_lock = asyncio.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def to_dynamodb(value: Any) -> Any:
    """Convert Python floats into DynamoDB-compatible Decimal values."""
    if isinstance(value, float):
        return Decimal(str(value))

    if isinstance(value, dict):
        return {key: to_dynamodb(item) for key, item in value.items()}

    if isinstance(value, list):
        return [to_dynamodb(item) for item in value]

    if isinstance(value, tuple):
        return [to_dynamodb(item) for item in value]

    return value


def from_dynamodb(value: Any) -> Any:
    """Convert DynamoDB Decimal values into JSON-compatible numbers."""
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)

    if isinstance(value, dict):
        return {key: from_dynamodb(item) for key, item in value.items()}

    if isinstance(value, list):
        return [from_dynamodb(item) for item in value]

    return value


def normalize_job(item: dict[str, Any]) -> dict[str, Any]:
    """
    Normalize both current CodeLens jobs and legacy S3 upload records.

    Legacy records contain fields such as:
    job_id, filename, s3_key, status and completed_at.
    """
    item = from_dynamodb(item)

    job_id = item["job_id"]
    timestamp = (
        item.get("created_at")
        or item.get("completed_at")
        or now_iso()
    )

    project_name = (
        item.get("project_name")
        or item.get("filename")
        or "Imported upload"
    )

    status = item.get("status", "queued")

    stage = item.get("stage") or status

    message = item.get("message")
    if not message:
        message = (
            f"Previously recorded job with status {status}."
            if item.get("filename")
            else f"Job status: {status}."
        )

    history = item.get("history")
    if not history:
        history = [
            {
                "status": status,
                "stage": stage,
                "message": message,
                "timestamp": item.get("completed_at") or timestamp,
            }
        ]

    return {
        "job_id": job_id,
        "project_name": project_name,
        "source_type": item.get("source_type", "zip"),
        "source_reference": (
            item.get("source_reference") or item.get("s3_key")
        ),
        "requested_by": item.get("requested_by"),
        "options": item.get("options") or {},
        "status": status,
        "stage": stage,
        "message": message,
        "created_at": timestamp,
        "updated_at": item.get("updated_at") or timestamp,
        "started_at": item.get("started_at"),
        "completed_at": item.get("completed_at"),
        "results": item.get("results"),
        "error": item.get("error"),
        "history": history,
    }


def dynamodb_error(exc: Exception) -> HTTPException:
    """Return a safe error without exposing AWS credentials or internals."""
    print(f"DynamoDB operation failed: {type(exc).__name__}")
    return HTTPException(
        status_code=503,
        detail="Job storage is temporarily unavailable.",
    )


class CreateJobRequest(BaseModel):
    project_name: str = Field(min_length=1, max_length=255)
    source_type: Literal["zip", "github"] = "zip"
    source_reference: str | None = Field(default=None, max_length=2048)
    requested_by: str | None = Field(default=None, max_length=255)
    options: dict[str, Any] = Field(default_factory=dict)


class UpdateJobRequest(BaseModel):
    status: JobStatus
    stage: str | None = Field(default=None, max_length=100)
    message: str | None = Field(default=None, max_length=1000)
    source_reference: str | None = Field(default=None, max_length=2048)
    results: dict[str, Any] | None = None
    error: str | None = Field(default=None, max_length=2000)


ALLOWED_TRANSITIONS = {
    "queued": {"processing", "failed"},
    "processing": {"completed", "failed"},
    "completed": set(),
    "failed": set(),
}


@app.get("/")
async def root():
    return {
        "service": "job-management",
        "version": app.version,
        "storage": "dynamodb" if dynamodb_table else "in_memory",
        "table": DYNAMODB_TABLE_NAME if dynamodb_table else None,
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "job-management"}


@app.post("/jobs", status_code=201)
async def create_job(request: CreateJobRequest):
    project_name = request.project_name.strip()

    if not project_name:
        raise HTTPException(
            status_code=400,
            detail="project_name cannot be blank.",
        )

    job_id = str(uuid4())
    timestamp = now_iso()

    job = {
        "job_id": job_id,
        "project_name": project_name,
        "source_type": request.source_type,
        "source_reference": request.source_reference,
        "requested_by": request.requested_by,
        "options": request.options,
        "status": "queued",
        "stage": "queued",
        "message": "Analysis job created and waiting to be processed.",
        "created_at": timestamp,
        "updated_at": timestamp,
        "started_at": None,
        "completed_at": None,
        "results": None,
        "error": None,
        "history": [
            {
                "status": "queued",
                "stage": "queued",
                "message": "Job created.",
                "timestamp": timestamp,
            }
        ],
    }

    if dynamodb_table:
        try:
            await asyncio.to_thread(
                dynamodb_table.put_item,
                Item=to_dynamodb(job),
                ConditionExpression="attribute_not_exists(job_id)",
            )
        except Exception as exc:
            raise dynamodb_error(exc) from exc
    else:
        async with jobs_lock:
            jobs[job_id] = job

    return job


@app.get("/jobs")
async def list_jobs(
    status: JobStatus | None = Query(default=None),
    requested_by: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=1000, ge=1, le=1000),
):
    """List jobs, optionally scoped to one authenticated owner.

    Scan DynamoDB page-by-page so older jobs are not silently omitted after
    the first 100 records. API Gateway supplies requested_by from the
    verified Cognito identity; the browser never supplies this value.
    """
    if dynamodb_table:
        try:
            records = []
            last_key = None
            while True:
                kwargs = {"Limit": 100}
                if last_key:
                    kwargs["ExclusiveStartKey"] = last_key
                response = await asyncio.to_thread(dynamodb_table.scan, **kwargs)
                records.extend(normalize_job(item) for item in response.get("Items", []))
                last_key = response.get("LastEvaluatedKey")
                if not last_key:
                    break
        except Exception as exc:
            raise dynamodb_error(exc) from exc
    else:
        async with jobs_lock:
            records = list(jobs.values())

    if requested_by is not None:
        records = [job for job in records if job.get("requested_by") == requested_by]
    if status:
        records = [job for job in records if job["status"] == status]

    records.sort(key=lambda job: job["created_at"], reverse=True)
    selected = records[:limit]
    return {"count": len(selected), "jobs": selected}


async def find_job(job_id: str) -> dict[str, Any]:
    if dynamodb_table:
        try:
            response = await asyncio.to_thread(
                dynamodb_table.get_item,
                Key={"job_id": job_id},
                ConsistentRead=True,
            )

            item = response.get("Item")
            if item is None:
                raise HTTPException(
                    status_code=404,
                    detail="Job not found.",
                )

            return normalize_job(item)

        except HTTPException:
            raise
        except Exception as exc:
            raise dynamodb_error(exc) from exc

    async with jobs_lock:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Job not found.",
            )
        return job.copy()


@app.get("/jobs/{job_id}")
async def get_job(job_id: str):
    return await find_job(job_id)


@app.get("/jobs/{job_id}/status")
async def get_job_status(job_id: str):
    job = await find_job(job_id)

    return {
        "job_id": job["job_id"],
        "status": job["status"],
        "stage": job["stage"],
        "message": job["message"],
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
        "started_at": job["started_at"],
        "completed_at": job["completed_at"],
        "error": job["error"],
    }


@app.get("/jobs/{job_id}/results")
async def get_job_results(job_id: str):
    job = await find_job(job_id)

    if job["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Results are not ready. Current job status: {job['status']}.",
        )

    return {
        "job_id": job_id,
        "project_name": job["project_name"],
        "results": job["results"],
    }


@app.patch("/jobs/{job_id}")
async def update_job(job_id: str, request: UpdateJobRequest):
    job = await find_job(job_id)

    current = job["status"]

    if (
        request.status != current
        and request.status not in ALLOWED_TRANSITIONS[current]
    ):
        raise HTTPException(
            status_code=409,
            detail=f"Invalid status transition: {current} -> {request.status}.",
        )

    if request.results is not None:
        result_size = len(str(request.results).encode("utf-8"))
        if result_size > MAX_RESULT_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Job results exceed the 2 MB limit.",
            )

    timestamp = now_iso()

    stage = request.stage or request.status
    message = request.message or f"Job status updated to {request.status}."

    history_entry = {
        "status": request.status,
        "stage": stage,
        "message": message,
        "timestamp": timestamp,
    }

    if dynamodb_table:
        update_parts = [
            "#status = :status",
            "#stage = :stage",
            "#message = :message",
            "#updated_at = :updated_at",
            "#history = list_append(if_not_exists(#history, :empty), :entry)",
        ]

        names = {
            "#status": "status",
            "#stage": "stage",
            "#message": "message",
            "#updated_at": "updated_at",
            "#history": "history",
        }

        values = {
            ":status": request.status,
            ":stage": stage,
            ":message": message,
            ":updated_at": timestamp,
            ":empty": [],
            ":entry": [history_entry],
            ":current": current,
        }

        if request.status == "processing" and not job["started_at"]:
            update_parts.append("#started_at = :started_at")
            names["#started_at"] = "started_at"
            values[":started_at"] = timestamp

        if request.status in ("completed", "failed"):
            update_parts.append("#completed_at = :completed_at")
            names["#completed_at"] = "completed_at"
            values[":completed_at"] = timestamp

        if request.results is not None:
            update_parts.append("#results = :results")
            names["#results"] = "results"
            values[":results"] = to_dynamodb(request.results)

        if request.error is not None:
            update_parts.append("#error = :error")
            names["#error"] = "error"
            values[":error"] = request.error

        if request.source_reference is not None:
            update_parts.append("#source_reference = :source_reference")
            names["#source_reference"] = "source_reference"
            values[":source_reference"] = request.source_reference

        try:
            response = await asyncio.to_thread(
                dynamodb_table.update_item,
                Key={"job_id": job_id},
                UpdateExpression="SET " + ", ".join(update_parts),
                ConditionExpression="#status = :current",
                ExpressionAttributeNames=names,
                ExpressionAttributeValues=to_dynamodb(values),
                ReturnValues="ALL_NEW",
            )

            return normalize_job(response["Attributes"])

        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")

            if code == "ConditionalCheckFailedException":
                raise HTTPException(
                    status_code=409,
                    detail="Job was modified concurrently. Please retry.",
                ) from exc

            raise dynamodb_error(exc) from exc

        except Exception as exc:
            raise dynamodb_error(exc) from exc

    async with jobs_lock:
        job = jobs.get(job_id)

        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")

        if job["status"] != current:
            raise HTTPException(
                status_code=409,
                detail="Job was modified concurrently. Please retry.",
            )

        job["status"] = request.status
        job["stage"] = stage
        job["message"] = message
        job["updated_at"] = timestamp

        if request.status == "processing" and job["started_at"] is None:
            job["started_at"] = timestamp

        if request.status in ("completed", "failed"):
            job["completed_at"] = timestamp

        if request.results is not None:
            job["results"] = request.results

        if request.error is not None:
            job["error"] = request.error

        if request.source_reference is not None:
            job["source_reference"] = request.source_reference

        job["history"].append(history_entry)

        return job


@app.delete("/jobs/{job_id}", status_code=200)
async def delete_job(job_id: str):
    if dynamodb_table:
        try:
            await asyncio.to_thread(
                dynamodb_table.delete_item,
                Key={"job_id": job_id},
                ConditionExpression="#status <> :processing",
                ExpressionAttributeNames={
                    "#status": "status",
                },
                ExpressionAttributeValues={
                    ":processing": "processing",
                },
            )

            return {
                "message": "Job deleted.",
                "job_id": job_id,
            }

        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")

            if code == "ConditionalCheckFailedException":
                existing = await find_job(job_id)

                if existing["status"] == "processing":
                    raise HTTPException(
                        status_code=409,
                        detail="Cannot delete a processing job.",
                    ) from exc

                raise HTTPException(
                    status_code=404,
                    detail="Job not found.",
                ) from exc

            raise dynamodb_error(exc) from exc

        except Exception as exc:
            raise dynamodb_error(exc) from exc

    async with jobs_lock:
        job = jobs.get(job_id)

        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")

        if job["status"] == "processing":
            raise HTTPException(
                status_code=409,
                detail="Cannot delete a processing job.",
            )

        del jobs[job_id]

    return {
        "message": "Job deleted.",
        "job_id": job_id,
    }
