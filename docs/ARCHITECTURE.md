# CodeLens v2 architecture

## Request flow

1. React frontend sends a project submission to the API Gateway.
2. API Gateway creates a job through Job Management.
3. Ingestion validates and stages a ZIP/public Git repository.
4. Code Understanding parses Python files with `ast` and emits a project map.
5. Analyzer runs deterministic static checks (planned: Ruff, Bandit, Radon and Pylint).
6. Test Runner discovers and executes tests in a hardened isolated environment.
7. AI Recommendation uses Amazon Bedrock to explain known findings and suggest improvements.
8. Report Service combines results and produces JSON/PDF output.
9. Job Management stores status and result references.

## AWS target

- Amazon ECR: one repository per service image (already created for the v2 services).
- Amazon ECS with Fargate: run the eight backend services as separate tasks/services.
- Application Load Balancer: HTTPS entry point and routing to the API Gateway.
- Amazon S3: source archives and generated reports; block public access.
- Amazon SQS: asynchronous analysis work queue.
- Amazon DynamoDB: job/project metadata (choose one persistence strategy; do not add a second DB without a clear need).
- Amazon Cognito: user authentication and JWT issuer.
- Amazon Bedrock: explanations and recommendations, not the source of truth for detected issues.
- Amazon CloudWatch: logs, metrics and alarms.
- React frontend: S3 + CloudFront for static hosting.

Fargate is a compute option for ECS, not a separate application microservice.
VPC, IAM, security groups, ACM and Route 53 are supporting infrastructure.

## Trust boundaries

Uploaded source code is untrusted. Do not execute it in the API Gateway.
The eventual Test Runner must execute code in a hardened isolated runtime with strict
resource limits, short timeouts, restricted filesystem access and no network by default.
The starter Test Runner does not execute uploaded code.
