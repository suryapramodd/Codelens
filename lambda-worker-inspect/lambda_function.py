
import json
import logging
import os
import ipaddress
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

logger = logging.getLogger()
logger.setLevel(logging.INFO)

WORKER_SHARED_TOKEN = os.environ.get("WORKER_SHARED_TOKEN", "")


def validate_processor_url(value):
    """Accept only HTTP URLs pointing to private IPv4 addresses on port 8000."""
    try:
        parsed = urlparse(value)
        if parsed.scheme != "http" or parsed.port != 8000:
            raise ValueError()

        address = ipaddress.ip_address(parsed.hostname)

        if not isinstance(address, ipaddress.IPv4Address):
            raise ValueError()

        if not address.is_private:
            raise ValueError()

        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            raise ValueError()

        return f"http://{address}:8000"

    except (ValueError, TypeError):
        raise ValueError("Invalid private processor URL in SQS message.")


def process_record(record):
    job = json.loads(record.get("body", "{}"))

    required = {"job_id", "filename", "s3_key", "processor_url"}

    if not required.issubset(job):
        raise ValueError("SQS message is missing required fields.")

    processor_url = validate_processor_url(job["processor_url"])

    logger.info("Dispatching job %s", job["job_id"])

    body = json.dumps({
        "job_id": job["job_id"],
        "filename": job["filename"],
        "s3_key": job["s3_key"]
    }).encode("utf-8")

    request = Request(
        f"{processor_url}/internal/process-job",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Worker-Token": WORKER_SHARED_TOKEN
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=100) as response:
            result = json.loads(response.read().decode("utf-8"))

            logger.info(
                "Job %s returned status %s",
                job["job_id"],
                result.get("status")
            )

    except HTTPError as exc:
        logger.exception("HTTP failure for job %s", job["job_id"])
        raise RuntimeError(f"Processor returned HTTP {exc.code}") from exc

    except (URLError, TimeoutError, OSError) as exc:
        logger.exception("Connection failure for job %s", job["job_id"])
        raise RuntimeError("Processor connection failed") from exc


def lambda_handler(event, context):
    if not WORKER_SHARED_TOKEN:
        raise RuntimeError("WORKER_SHARED_TOKEN is not configured.")

    records = event.get("Records", [])
    logger.info("Received %d SQS messages", len(records))

    for record in records:
        process_record(record)

    return {
        "statusCode": 200,
        "processed_count": len(records)
    }
