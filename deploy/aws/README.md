# Stage 10 Deployment Guide — AWS Cloud (`ap-southeast-2`) & Live Web Link

Confirmed architecture for automated **9:00 AM IST daily** (`cron(30 3 * * ? *)`) runs in AWS account **`218133495149`** (`ap-southeast-2`, Sydney — permitted by your AWS Organization SCP `p-x95latq0`, whereas `ap-south-1` is blocked):

- **Compute:** ECS Fargate (`0.5 vCPU`, `1 GB RAM`) running headless Chromium inside our Docker container (`mcr.microsoft.com/playwright/python:v1.49.1-noble`).
- **Schedule:** Amazon EventBridge Scheduler triggering at `03:30 UTC` (`9:00 AM IST`) every morning.
- **Persistence & Option A Live Web Link:** Amazon S3 bucket (`stock-market-automation-218133495149-ap-south` in `ap-southeast-2`) storing `input/expected_prices.xlsx`, `output/stock_market_results.xlsx`, failure screenshots, logs, and `index.html` + `downloads/stock_market_results.xlsx`, served cleanly over HTTPS via **Amazon CloudFront** (`E1RMCA7Z90ITI0` -> `https://d3djbpe280xavm.cloudfront.net/`).
- **Alerts:** Amazon **SNS** email subscription sending `CROSSING_BELOW` (`< $70.00`) and `RECOVERY` (`>= $70.00`) messages directly to your inbox.
- **Observability:** Amazon CloudWatch Logs (`/ecs/stock-market-automation`, 14-day retention).

---

## Step 1: Verify Local Docker Build & Dry-Run First (Zero AWS Spend)

Make sure **Docker Desktop** is open and running (`docker info` shows a Server section), then run:

```powershell
# 1. Build the Linux Playwright + Python container locally
docker build -t stock-market-automation:latest .

# 2. Verify configuration inside the container
docker run --rm stock-market-automation:latest --check-config

# 3. Run full offline dry-run A -> C -> B inside the container and build HTML dashboard
docker run --rm stock-market-automation:latest --scenario all --dry-run --build-dashboard
```

---

## Step 2: AWS Provisioning Status (`ap-southeast-2`)

Provisioned manually in AWS Console:

1. **S3 Bucket (`PROVISIONED`):** `stock-market-automation-218133495149-ap-south` (`ap-southeast-2`, `input/expected_prices.xlsx` uploaded `5,130` bytes, OAC Bucket Policy attached).
2. **CloudFront (`PROVISIONED`):** `stock-market-dashboard` (`E1RMCA7Z90ITI0`, `https://d3djbpe280xavm.cloudfront.net/`, OAC `E2G8H8OJZF03I2`, `DefaultRootObject=index.html`, Free `$0/mo` plan).
3. **SNS Topic (`PROVISIONED`):** Standard topic `stock-market-alerts` (`arn:aws:sns:ap-southeast-2:218133495149:stock-market-alerts`) with Email subscription `Confirmed`.
4. **ECR (`PROVISIONED`):** Private repository `218133495149.dkr.ecr.ap-southeast-2.amazonaws.com/stock-market-automation:latest` pushed (`989.82 MB`, `ap-southeast-2`).
5. **CloudWatch Logs (`PROVISIONED`):** Log group `/ecs/stock-market-automation` in `ap-southeast-2` (`5`-day retention, deletion protection enabled).
6. **IAM Roles (`PROVISIONED`):** `ecsTaskExecutionRole` (`AmazonECSTaskExecutionRolePolicy`) and `StockAutomationTaskRole` (inline `StockAppScopedS3AndSns` scoped to S3 bucket + SNS topic).
7. **ECS Fargate (`NEXT`):** Next: create cluster `stock-market-cluster` & Task Definition `stock-market-task` (`STAGE10_AWS_ENABLED=true`, `STAGE10_SNS_ENABLED=true`, `AWS_REGION=ap-southeast-2`, `AWS_S3_BUCKET=stock-market-automation-218133495149-ap-south`, `AWS_SNS_TOPIC_ARN=arn:aws:sns:ap-southeast-2:218133495149:stock-market-alerts`) and test one manual run.
8. **EventBridge Scheduler (`PENDING`):** Configure 9:00 AM IST daily schedule (`cron(0 9 * * ? *)` `Asia/Kolkata` or `cron(30 3 * * ? *)` UTC).
