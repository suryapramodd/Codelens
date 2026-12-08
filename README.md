# CodeLens — Intelligent Code Review Platform

\<p align="center">
&#x20; \<strong>Analyze. Understand. Improve.\</strong>
\</p>

\<p align="center">   A cloud-native, microservices-based platform for automated Python code analysis, security inspection, test evaluation, and intelligent code improvement recommendations. \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" alt="Python"/>   \<img src="[https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB](https://img.shields.io/badge/React-20232A?style=for-the-badge\&logo=react\&logoColor=61DAFB)" alt="React"/>   \<img src="[https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" alt="FastAPI"/>   \<img src="[https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge\&logo=docker\&logoColor=white)" alt="Docker"/>   \<img src="[https://img.shields.io/badge/AWS-232F3E?style=for-the-badge&logo=amazonaws&logoColor=white](https://img.shields.io/badge/AWS-232F3E?style=for-the-badge\&logo=amazonaws\&logoColor=white)" alt="AWS"/> \</p>

---

## Overview

**CodeLens** is an intelligent code review platform designed to automate the process of understanding, analyzing, and evaluating Python projects.

Traditional code reviews can be time-consuming and require developers to manually inspect code quality, identify security vulnerabilities, understand project structure, and validate test coverage.

CodeLens brings these activities together in a unified platform using independently deployable microservices and cloud infrastructure.

Users can submit a Python project through a ZIP archive or a public GitHub repository and receive a consolidated analysis report containing code quality findings, security issues, code complexity insights, test results, and improvement recommendations.

The platform also generates a transparent **Project Health Score (0–100)** based on available analysis evidence.

## Key Features

- **Project Ingestion:** Submit Python projects through ZIP uploads or public GitHub repository URLs.
- **Code Understanding:** Analyze Python source files using Abstract Syntax Trees (AST) and extract modules, functions, classes, imports, and dependency relationships.
- **Static Code Analysis:** Identify code quality issues and potential vulnerabilities using Ruff, Bandit, Radon, and Pylint.
- **Security Analysis:** Detect potentially unsafe coding patterns and security-related findings.
- **Test Evaluation:** Discover and evaluate pytest tests, with test execution controls.
- **AI-Powered Recommendations:** Generate explanations and improvement suggestions using Amazon Bedrock, with a local fallback mode.
- **Project Health Score:** Calculate a severity-weighted score based on available analysis evidence.
- **Report Generation:** Generate downloadable JSON and PDF analysis reports.
- **Analysis Dashboard:** View analysis history, findings, test results, and project reports.
- **Microservices Architecture:** Independently structured services packaged as Docker containers.

## System Architecture

CodeLens follows a distributed microservices architecture where each service handles a dedicated responsibility.

### Architecture Overview

```mermaid
flowchart TD
    U[User] --> FE[React Frontend]
    FE --> AG[API Gateway]

    AG --> IN[Ingestion Service]
    AG --> CU[Code Understanding Service]
    AG --> AN[Analyzer Service]
    AG --> TR[Test Runner Service]
    AG --> AI[AI Recommendation Service]
    AG --> JM[Job Management Service]
    AG --> RS[Report Service]

    IN --> S3[(Amazon S3)]
    JM --> DDB[(Amazon DynamoDB)]
    AI --> BR[Amazon Bedrock]
    RS --> S3

    RS --> OUT[JSON / PDF Reports]
    OUT --> FE
```

### Microservices

| Service            | Port | Responsibility                                           |
| ------------------ | ---: | -------------------------------------------------------- |
| API Gateway        | 8000 | Coordinates requests and orchestrates analysis workflows |
| Ingestion          | 8001 | Accepts and validates project source input               |
| Code Understanding | 8002 | Extracts Python symbols and dependency relationships     |
| Analyzer           | 8003 | Performs static code quality and security analysis       |
| Test Runner        | 8004 | Discovers and evaluates pytest tests                     |
| AI Recommendation  | 8005 | Generates explanations and improvement suggestions       |
| Job Management     | 8006 | Tracks analysis jobs and their status                    |
| Report Service     | 8007 | Generates JSON and PDF reports                           |

Each backend service has its own Dockerfile and can be built independently.

## Technology Stack

### Frontend

- React 18
- Vite
- JavaScript
- AWS Amplify
- Lucide React

### Backend

- Python
- FastAPI
- Uvicorn
- REST APIs
- Pydantic

### Code Analysis

- Python AST
- Ruff
- Bandit
- Radon
- Pylint
- Pytest
- Pytest-Cov

### Containerization and Orchestration

- Docker
- Docker Compose
- Amazon ECS
- AWS Fargate
- Amazon ECR
- Kubernetes (local deployment demonstration)

### AWS Cloud Services

- **Amazon ECS:** Container orchestration and microservices deployment.
- **Amazon ECR:** Docker image storage and management.
- **Application Load Balancer:** HTTP/HTTPS traffic routing to the application.
- **Amazon S3:** Source archive and generated report storage.
- **Amazon DynamoDB:** Job and project metadata persistence.
- **Amazon Cognito:** User authentication.
- **Amazon Bedrock:** AI-powered explanations and recommendations.
- **Amazon CloudWatch:** Logging and monitoring.

## Project Structure

```text
CodeLens/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── Dockerfile
│   ├── Dockerfile.prod
│   └── package.json
│
├── services/
│   ├── api-gateway/
│   │   ├── app/
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   │
│   ├── ingestion/
│   ├── code-understanding/
│   ├── analyzer/
│   ├── test-runner/
│   ├── ai-recommendation/
│   ├── job-management/
│   └── report-service/
│
├── demo-projects/
│   ├── 01_Clean_Project.zip
│   ├── 02_Code_Quality_Issues.zip
│   ├── 03_Security_Findings.zip
│   ├── 04_Test_Failures.zip
│   ├── 05_Complexity_Project.zip
│   └── 06_Mixed_Review_Project.zip
│
├── docs/
│   ├── ARCHITECTURE.md
│   └── IMPLEMENTATION_PLAN.md
│
├── scripts/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

Install the following before running the project:

- Python 3.10+
- Node.js and npm
- Docker Desktop
- Docker Compose
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/CodeLens.git
cd CodeLens
```

### 2. Configure Environment Variables

Create your local environment configuration using the example file.

```bash
copy .env.example .env
```

The frontend supports a local demo authentication mode.

Example configuration:

```env
VITE_API_URL=http://localhost:8000
VITE_REPORT_API_URL=http://localhost:8007
VITE_AUTH_MODE=demo
VITE_COGNITO_REGION=ap-south-1
VITE_COGNITO_USER_POOL_ID=
VITE_COGNITO_USER_POOL_CLIENT_ID=
```

For Cognito authentication, configure the appropriate User Pool ID and App Client ID.

Never commit credentials, access keys, secret keys, or private configuration files.

### 3. Configure Docker Compose

Review `docker-compose.yml` before starting the stack.

The supplied configuration contains an environment-specific Windows AWS credentials mount and AWS resource settings. Replace these with your own configuration or remove the cloud-dependent settings for a local-only setup.

For AWS-backed functionality, configure the required AWS resources, IAM permissions, and credentials.

### 4. Build and Run the Microservices

From the project root:

```bash
docker compose up --build
```

To run the services in detached mode:

```bash
docker compose up -d --build
```

Check the running containers:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f
```

Stop the application:

```bash
docker compose down
```

### 5. Start the Frontend Separately (Optional)

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

The frontend requires the backend API Gateway to be available at the configured API URL.

## API Endpoints

The following are the main application and service endpoints.

### API Gateway — Port 8000

| Method | Endpoint                        | Description                             |
| ------ | ------------------------------- | --------------------------------------- |
| GET    | `/health`                       | Health check                            |
| GET    | `/services`                     | Service information                     |
| POST   | `/projects/analyze`             | Submit a ZIP-based project for analysis |
| POST   | `/projects/analyze/github`      | Analyze a public GitHub repository      |
| GET    | `/jobs`                         | Retrieve analysis jobs                  |
| GET    | `/jobs/{job_id}`                | Retrieve job details                    |
| GET    | `/reports/{report_id}/download` | Download a report                       |

### Other Microservices

| Service            | Endpoint          | Description                    |
| ------------------ | ----------------- | ------------------------------ |
| Ingestion          | `/github/archive` | GitHub source ingestion        |
| Code Understanding | `/analyze`        | Python code structure analysis |
| Analyzer           | `/analyze`        | Static code analysis           |
| Test Runner        | `/run-tests`      | Test discovery and execution   |
| AI Recommendation  | `/recommend`      | Generate recommendations       |
| Job Management     | `/jobs`           | Job management operations      |
| Report Service     | `/reports`        | Report generation              |

Each service also exposes a `/health` endpoint.

API documentation is available through FastAPI's Swagger UI when the corresponding service is running:

```text
http://localhost:8000/docs
http://localhost:8001/docs
http://localhost:8002/docs
http://localhost:8003/docs
http://localhost:8004/docs
http://localhost:8005/docs
http://localhost:8006/docs
http://localhost:8007/docs
```

## Project Health Score

CodeLens calculates a transparent project health score between 0 and 100.

The scoring mechanism uses severity-weighted deductions from static analysis findings.

| Severity      | Deduction per finding |
| ------------- | --------------------: |
| Critical      |                    20 |
| High          |                    10 |
| Medium        |                     5 |
| Low           |                     1 |
| Informational |                  0.25 |

The final score is bounded between 0 and 100.

```text
Project Health Score = 100 - Total Severity-Weighted Deductions
```

The score is an automated indicator based on available analysis evidence. Missing test or quality metrics are treated as unavailable rather than automatically classified as failures.

## Testing

The repository includes six demonstration projects designed to exercise different analysis scenarios.

| Demo Project         | Purpose                                |
| -------------------- | -------------------------------------- |
| Clean Project        | Baseline project with clean code       |
| Code Quality Issues  | Demonstrates code quality findings     |
| Security Findings    | Demonstrates security-related findings |
| Test Failures        | Demonstrates failing test scenarios    |
| Complexity Project   | Demonstrates code complexity analysis  |
| Mixed Review Project | Combines multiple analysis scenarios   |

Health checks can be performed using:

```bash
curl http://localhost:8000/health
curl http://localhost:8003/health
curl http://localhost:8007/health
```

## Security Considerations

- Uploaded source code must be treated as untrusted input.
- Static analysis should not require executing uploaded source files.
- Test execution must take place in a properly isolated and restricted environment.
- AWS credentials must never be committed to the repository.
- AWS resources should follow least-privilege IAM policies.
- S3 buckets should retain Block Public Access settings.
- Internal microservices should not be exposed directly to the public internet.

**Important:** The supplied Docker Compose configuration enables `CODELENS_ENABLE_UNSAFE_LOCAL_EXECUTION=true` for the Test Runner. This is intended only for trusted local demonstration projects. Do not use this setting with untrusted uploaded code or expose the service publicly. A hardened execution sandbox is required for production use.

## Documentation

Additional technical documentation is available in the `docs/` directory:

- [System Architecture](docs/ARCHITECTURE.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Service Catalog](SERVICE_CATALOG.md)

## Deployment

The project includes Docker-based deployment configurations and AWS task-definition files.

The cloud deployment architecture uses containerized microservices with Amazon ECS and Fargate, Amazon ECR for image storage, and an Application Load Balancer for application traffic.

Supporting AWS integrations include S3, DynamoDB, Cognito, Bedrock, and CloudWatch.

**Deployment status:** The AWS infrastructure used for the project demonstration has been decommissioned to avoid ongoing cloud charges. The repository contains the project source and deployment configuration; a live hosted instance is not currently available.


\<p align="center">
&#x20; \<strong>CodeLens — Making Code Reviews Smarter.\</strong>
\</p>
