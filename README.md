# CodeLens — Intelligent Code Review Platform

### Analyze. Understand. Improve.

A cloud-native, microservices-based platform for automated Python code analysis, security inspection, test evaluation, and intelligent code improvement recommendations.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-232F3E?style=for-the-badge&logo=amazonaws&logoColor=white)

---

## Overview

**CodeLens** is an intelligent code review platform designed to automate the process of understanding, analyzing, and evaluating Python projects.

Traditional code reviews can be time-consuming and require developers to manually inspect code quality, identify security vulnerabilities, understand project structure, and validate test coverage.

CodeLens brings these activities together in a unified platform using independently structured microservices and cloud infrastructure.

Users can submit a Python project through a ZIP archive or a public GitHub repository and receive a consolidated analysis report containing code quality findings, security issues, code complexity insights, test results, and improvement recommendations.

The platform also generates a transparent **Project Health Score (0–100)** based on available analysis evidence.

## Key Features

- **Project Ingestion:** Submit Python projects through ZIP uploads or public GitHub repository URLs.
- **Code Understanding:** Analyze Python source files using Abstract Syntax Trees (AST) to extract modules, functions, classes, imports, and dependency relationships.
- **Static Code Analysis:** Identify code quality issues and potential vulnerabilities using Ruff, Bandit, Radon, and Pylint.
- **Security Analysis:** Detect potentially unsafe coding patterns and security-related findings.
- **Test Evaluation:** Discover and evaluate pytest tests, including test execution results and coverage information.
- **AI-Powered Recommendations:** Generate explanations and improvement suggestions using Amazon Bedrock.
- **Project Health Score:** Calculate a severity-weighted score based on available analysis evidence.
- **Report Generation:** Generate downloadable JSON and PDF analysis reports.
- **Analysis Dashboard:** View analysis history, findings, test results, and project reports.
- **Microservices Architecture:** Independently structured backend services packaged as Docker containers.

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

| Service | Port | Responsibility |
|---|---:|---|
| API Gateway | 8000 | Coordinates requests and orchestrates analysis workflows |
| Ingestion | 8001 | Validates and retrieves project source input |
| Code Understanding | 8002 | Extracts Python symbols and dependency relationships |
| Analyzer | 8003 | Performs static code quality and security analysis |
| Test Runner | 8004 | Discovers and evaluates pytest tests |
| AI Recommendation | 8005 | Generates explanations and improvement suggestions |
| Job Management | 8006 | Tracks analysis jobs and their status |
| Report Service | 8007 | Generates JSON and PDF reports |

The backend consists of eight independently structured services. The React frontend provides the user-facing interface.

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
- HTTPX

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

| AWS Service | Purpose |
|---|---|
| Amazon ECS | Container orchestration and microservices deployment |
| AWS Fargate | Serverless compute option for ECS containers |
| Amazon ECR | Docker image storage and management |
| Application Load Balancer | HTTP/HTTPS traffic routing |
| Amazon S3 | Source archive and generated report storage |
| Amazon DynamoDB | Job and project metadata persistence |
| Amazon Cognito | User authentication |
| Amazon Bedrock | AI-powered explanations and recommendations |
| Amazon CloudWatch | Logging and monitoring |

AWS integrations require appropriate cloud resources, IAM permissions, and configuration. The architecture documentation also describes additional services and infrastructure considered for future development.

## Project Structure

```text
CodeLens-v2/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── Dockerfile
│   ├── Dockerfile.prod
│   ├── nginx/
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
├── docker-compose.yml
├── .env.example
├── .gitignore
├── SERVICE_CATALOG.md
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

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Configure Environment Variables

Create your local environment configuration using the example file.

For Windows CMD:

```cmd
copy .env.example .env
```

For Linux/macOS:

```bash
cp .env.example .env
```

Example frontend configuration:

```env
VITE_API_URL=http://localhost:8000
VITE_REPORT_API_URL=http://localhost:8007

VITE_AUTH_MODE=demo

VITE_COGNITO_REGION=ap-south-1
VITE_COGNITO_USER_POOL_ID=
VITE_COGNITO_USER_POOL_CLIENT_ID=
```

The frontend supports a local demo authentication mode.

For Cognito authentication, configure the appropriate User Pool ID and App Client ID.

Never commit credentials, AWS access keys, secret keys, or private configuration files.

### 3. Configure AWS Credentials

Some backend services integrate with AWS services such as S3, DynamoDB, and Bedrock.

Configure your AWS credentials and profile if you want to use these integrations.

For example:

```bash
aws configure
```

Ensure that the required AWS resources exist and that the configured IAM identity has the necessary permissions.

**Important:** Review `docker-compose.yml` before starting the application. The supplied configuration contains a machine-specific Windows AWS credentials mount. Replace it with your own credentials configuration or remove the cloud-dependent settings when adapting the application for local-only use.

### 4. Build and Run the Microservices

From the project root:

```bash
docker compose up --build
```

To run the services in detached mode:

```bash
docker compose up -d --build
```

Check running containers:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs -f
```

View logs for a specific service:

```bash
docker compose logs -f api-gateway
```

Stop the application:

```bash
docker compose down
```

### 5. Access the Application

Once the frontend and backend services have started:

| Component | URL |
|---|---|
| React Frontend | http://localhost:5173 |
| API Gateway | http://localhost:8000 |
| API Gateway Swagger UI | http://localhost:8000/docs |
| API Gateway Health | http://localhost:8000/health |
| Job Management | http://localhost:8006 |
| Report Service | http://localhost:8007 |

The other backend services communicate through the internal Docker Compose network.

### 6. Run the Frontend Separately (Optional)

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

The frontend requires the API Gateway to be available at the configured API URL.

## API Endpoints

The API Gateway exposes the main application endpoints.

### API Gateway — Port 8000

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Gateway health check |
| GET | `/services` | Check backend service availability |
| POST | `/projects/analyze` | Submit a ZIP-based project for analysis |
| POST | `/projects/analyze/github` | Analyze a public GitHub repository |
| GET | `/jobs` | Retrieve analysis jobs |
| GET | `/jobs/{job_id}` | Retrieve job details |
| GET | `/reports/{report_id}/download` | Download a generated report |

### Internal Microservice Endpoints

| Service | Endpoint | Description |
|---|---|---|
| Ingestion | `/github/archive` | Retrieve and validate public GitHub repository archives |
| Code Understanding | `/analyze` | Analyze Python project structure |
| Analyzer | `/analyze` | Perform static code analysis |
| Test Runner | `/run-tests` | Discover and execute tests |
| AI Recommendation | `/recommend` | Generate recommendations |
| Job Management | `/jobs` | Create and manage analysis jobs |
| Report Service | `/reports` | Generate and retrieve reports |

Each backend service also exposes a `/health` endpoint.

The internal service endpoints are accessible through the Docker network when running with Docker Compose.

## Project Health Score

CodeLens calculates a transparent project health score between 0 and 100.

The scoring mechanism uses severity-weighted deductions from available analysis findings.

| Severity | Deduction per finding |
|---|---:|
| Critical | 20 |
| High | 10 |
| Medium | 5 |
| Low | 1 |
| Informational | 0.25 |

The final score is bounded between 0 and 100.

```text
Project Health Score =
100 - Total Severity-Weighted Deductions
```

Test failures and errors can also contribute to the overall score.

The score is an automated indicator based on available analysis evidence. Missing test or quality metrics are treated as unavailable rather than automatically classified as failures.

## Testing

The repository includes six demonstration projects designed to exercise different analysis scenarios.

| Demo Project | Purpose |
|---|---|
| Clean Project | Baseline project with clean code |
| Code Quality Issues | Demonstrates code quality findings |
| Security Findings | Demonstrates security-related findings |
| Test Failures | Demonstrates failing test scenarios |
| Complexity Project | Demonstrates code complexity analysis |
| Mixed Review Project | Combines multiple analysis scenarios |

### Health Checks

Check whether the main services are responding:

```bash
curl http://localhost:8000/health
curl http://localhost:8006/health
curl http://localhost:8007/health
```

You can also check backend service availability through:

```text
http://localhost:8000/services
```

## Security Considerations

Security is an important consideration when analyzing user-submitted source code.

- Uploaded source code must be treated as untrusted input.
- Static analysis should not require executing uploaded source files.
- Test execution must take place in a properly isolated and restricted environment.
- AWS credentials must never be committed to the repository.
- AWS resources should follow least-privilege IAM policies.
- S3 buckets should retain Block Public Access settings.
- Internal microservices should not be exposed directly to the public internet.
- Uploaded archives should be validated to prevent unsafe file paths and malicious input.

**Important Test Runner warning:** The supplied Docker Compose configuration enables `CODELENS_ENABLE_UNSAFE_LOCAL_EXECUTION=true`. This is intended only for trusted local demonstration projects. Do not use this configuration with untrusted uploaded code or expose the Test Runner publicly. A hardened execution sandbox with resource limits, filesystem restrictions, timeouts, and network restrictions is required for production use.

## Documentation

Additional technical documentation is available in the `docs/` directory.

- [System Architecture](docs/ARCHITECTURE.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Service Catalog](SERVICE_CATALOG.md)

## Deployment

CodeLens includes Docker-based deployment configurations and AWS task-definition files.

The cloud deployment architecture uses:

- Amazon ECS and Fargate for containerized microservices.
- Amazon ECR for Docker image storage.
- Application Load Balancer for application traffic.
- Amazon S3 for project archives and generated reports.
- Amazon DynamoDB for job metadata.
- Amazon Cognito for authentication.
- Amazon Bedrock for AI-powered recommendations.
- Amazon CloudWatch for monitoring and logging.

The project was deployed and demonstrated using AWS cloud infrastructure.

**Current deployment status:** The AWS infrastructure used for the project demonstration has been decommissioned to avoid ongoing cloud charges. The source code and deployment configuration remain available in this repository, but a live hosted instance is not currently available.


---

### CodeLens — Making Code Reviews Smarter.

