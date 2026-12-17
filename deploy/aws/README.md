# Stage 10 Deployment Guide — AWS Cloud (`ap-south-1`) & Live Web Link

Confirmed architecture for automated **9:00 AM IST daily** (`cron(30 3 * * ? *)`) runs in AWS account **`218133495149`** (`ap-south-1`, Mumbai):

- **Compute:** ECS Fargate (`0.5 vCPU`, `1 GB RAM`) running headless Chromium inside our Docker container (`mcr.microsoft.com/playwright/python:v1.49.1-noble`).
- **Schedule:** Amazon EventBridge Scheduler triggering at `03:30 UTC` (`9:00 AM IST`) every morning.
- **Persistence & Option A Live Web Link:** Amazon S3 bucket storing `input/expected_prices.xlsx`, `output/stock_market_results.xlsx`, failure screenshots, logs, and `index.html` + `downloads/stock_market_results.xlsx`, served cleanly over HTTPS via **Amazon CloudFront** (Origin Access Control so the S3 bucket stays private).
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

## Step 2: AWS Provisioning (Run Only After Approving Cloud Spend)

Once you confirm Docker works locally and are ready to deploy to AWS `ap-south-1`:

1. Private S3 bucket `stock-market-automation-218133495149-ap-south` created (`ap-south-1`) with `config/expected_prices.xlsx` uploaded to `s3://.../input/expected_prices.xlsx`.
2. Create SNS topic `stock-market-alerts` in `ap-south-1`, subscribe your email address, and click **Confirm subscription** in the confirmation email from AWS.
3. Create ECR repository `stock-market-automation`, authenticate Docker (`aws ecr get-login-password`), tag, and push the image.
4. Create CloudWatch Log Group `/ecs/stock-market-automation` (`--retention-in-days 14`), IAM ECS execution/task roles (scoped strictly to your S3 bucket + SNS topic), ECS cluster `stock-market-cluster`, and Fargate Task Definition (`STAGE10_AWS_ENABLED=true`, `STAGE10_SNS_ENABLED=true`, `AWS_REGION=ap-south-1`, `AWS_S3_BUCKET=...`, `AWS_SNS_TOPIC_ARN=...`).
5. Create EventBridge Schedule (`cron(30 3 * * ? *)`, timezone `Asia/Kolkata` or `UTC 03:30`) targeting `stock-market-cluster` with `AssignPublicIp=ENABLED` (needed inside default VPC subnets to reach `rpachallenge.com`, S3, and SNS without NAT Gateway costs).
6. Attach CloudFront Distribution with Origin Access Control (OAC) pointing to S3 `index.html` (`DefaultRootObject = index.html`) to obtain your public HTTPS Live Web Link (`https://<dist-id>.cloudfront.net/`).
