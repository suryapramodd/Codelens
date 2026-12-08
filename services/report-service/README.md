# CodeLens Report Service (S3-persistent)

Port: `8007`

Generates JSON and PDF reports. When `S3_BUCKET` is configured, report JSON, PDF,
and metadata are stored in Amazon S3. Report lookup and downloads read directly
from S3, so they continue to work across ECS task restarts and replacements.

When `S3_BUCKET` is unset, the service retains its local-development storage mode.

## Environment

- `REPORT_DIR` (default `/app/data/reports`): temporary/local report working directory.
- `S3_BUCKET`: S3 bucket used for durable report storage. Set this in ECS.
- `S3_PREFIX` (default `reports`): object-key prefix.
- `AWS_REGION` (or `AWS_DEFAULT_REGION`): AWS region. ECS task role credentials are used automatically.

## Required IAM permissions

The ECS task role needs:
- `s3:PutObject` on `arn:aws:s3:::YOUR_BUCKET/reports/*`
- `s3:GetObject` on `arn:aws:s3:::YOUR_BUCKET/reports/*`

No public bucket access is required. Keep S3 Block Public Access enabled.

## Run locally

```powershell
docker build -t codelens-v2-report-service .
docker run --rm -p 8007:8007 -e S3_BUCKET=your-bucket -e AWS_REGION=ap-south-1 codelens-v2-report-service
```

For local S3 mode, provide AWS credentials through your normal local AWS credential mechanism.
Do not bake credentials into the image.

Health check: `http://localhost:8007/health`
