# Implementation plan

## Phase 0 — local foundation
- Run all containers with Docker Compose.
- Confirm health endpoints.
- Keep each service independently buildable.

## Phase 1 — ingestion
- ZIP validation: maximum compressed/uncompressed size, file count and nesting depth.
- Reject absolute paths, `..` traversal and symlinks.
- Public GitHub URL validation with SSRF protections.
- Upload validated archive to private S3 bucket.

## Phase 2 — code understanding
- Parse Python files using `ast` without executing them.
- Extract modules, imports, classes, functions and statically visible calls.
- Build file dependency edges and detect cycles.
- Return stable JSON suitable for React Flow.

## Phase 3 — deterministic analysis
- Ruff, Bandit, Radon and optionally Pylint.
- Normalize findings to a common schema.
- Include tool, rule ID, file, line, severity and evidence.

## Phase 4 — test execution
- Discover existing pytest tests.
- Run only inside a hardened isolated environment.
- Capture exit code, duration, stdout/stderr and coverage.
- Clearly distinguish generated tests from repository tests.

## Phase 5 — jobs and orchestration
- Persist ownership/status in DynamoDB.
- Use SQS for asynchronous work and retries.
- Add idempotency and job state transitions.

## Phase 6 — AI and reports
- Bedrock explains existing findings and suggests fixes.
- Never allow model output to create unverified findings.
- Calculate a transparent deterministic score.
- Generate JSON and PDF reports.

## Phase 7 — production readiness
- Cognito JWT validation, authorization, HTTPS, rate limits.
- CloudWatch logs/metrics, alarms, retention and cost controls.
- ECS task roles, least privilege, private networking where practical.
- Threat model and security review.

## Phase 8 — Kubernetes demonstration
- Reuse the same container images locally.
- Add Deployments, Services, ConfigMaps, Secrets, probes and resource limits.
- Use local Kubernetes (Docker Desktop Kubernetes or Minikube), not EKS for the student demo.
