---
day: 16
title: Virtual machines and purchasing options
summary: Instance families and sizes, placement, and how On-Demand, Savings Plans, reservations and Spot change the bill.
time: 2.5 h
aws: [EC2, EBS-backed AMIs, Savings Plans, Reserved Instances, Spot, Placement groups]
azure: [Virtual Machines, Reservations, Savings plan for compute, Spot VMs, Availability sets]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

VMs are still the backbone of most migrations. The architect decides the family, size, resilience model and purchasing mix. The purchasing mix alone often moves the bill by 40–70%.

## Key concepts

- **Families:** general purpose (AWS M/T, Azure D/B), compute optimised (C / F), memory optimised (R, X / E, M), storage optimised (I / L), accelerated (P, G, Inf, Trn / NC, ND, NV). Graviton (AWS Arm) and Azure Cobalt (Arm) offer better price-performance for many Linux workloads.
- **Burstable** (T-series, B-series) earn CPU credits when idle; great for dev and spiky low-average workloads, terrible for sustained CPU.
- **Placement:** AWS placement groups (cluster for low latency, spread for max isolation, partition for big distributed systems); Azure proximity placement groups, availability sets (fault/update domains in one data centre), zones.

| Purchasing model | AWS | Azure | Best for |
|---|---|---|---|
| Pay as you go | On-Demand | Pay-as-you-go | Unknown or short-lived load |
| Commit to spend | Compute Savings Plans (any family, region, Lambda, Fargate) | Savings plan for compute | Steady baseline that may change shape |
| Commit to a specific SKU | EC2 Instance Savings Plans, Reserved Instances | Reserved VM Instances | Very stable, known workloads |
| Spare capacity, can be evicted | Spot (2-minute warning) | Spot VMs (30-second warning) | Batch, CI, stateless, fault-tolerant |
| Bring licences | BYOL, Dedicated Hosts | **Azure Hybrid Benefit** for Windows Server/SQL, Dedicated Host | Existing Microsoft licences |

## Architect's lens

- **Layer the purchase:** cover the always-on baseline with a 1- or 3-year commitment, run the daily peak on On-Demand, and push interruptible work to Spot.
- **Right-size first, then commit.** Use AWS Compute Optimizer or Azure Advisor for two to four weeks of data before buying commitments.
- Azure Hybrid Benefit can cut Windows and SQL Server VM cost sharply for companies with Software Assurance. It is a favourite AZ-305 answer for "reduce cost of migrating Windows/SQL VMs".
- **Exam trap:** "must not be interrupted, runs 24/7 for 3 years" → Reserved/Savings Plan, never Spot.

## Hands-on lab

1. AWS: launch a Graviton instance with SSM access (no SSH keys, no public IP needed if you use a VPC endpoint or NAT):
   ```bash
   AMI=$(aws ssm get-parameters --names /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 --query "Parameters[0].Value" --output text)
   aws ec2 run-instances --image-id $AMI --instance-type t4g.micro \
     --iam-instance-profile Name=<ROLE_WITH_AmazonSSMManagedInstanceCore> \
     --tag-specifications 'ResourceType=instance,Tags=[{Key=lab,Value=day16}]'
   aws ssm start-session --target <INSTANCE_ID>
   ```
2. Compare prices: open the Spot placement score and Spot price history for `m7g.large` in `ap-southeast-2` (`aws ec2 describe-spot-price-history --instance-types m7g.large --product-descriptions "Linux/UNIX" --max-items 5`).
3. Azure: create a Spot VM with an eviction policy:
   ```bash
   az group create -n rg-day16 -l australiaeast
   az vm create -g rg-day16 -n vm-spot --image Ubuntu2404 --size Standard_B2s --priority Spot \
     --eviction-policy Deallocate --max-price -1 --admin-username azureuser --generate-ssh-keys --public-ip-address ""
   ```
4. Use the [AWS Pricing Calculator](https://calculator.aws/) and [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) to price 10 × 4 vCPU/16 GB Linux VMs 24/7 for a year: On-Demand vs 1-year commitment vs 3-year. Record the percentages.
5. Cleanup: terminate the instance; `az group delete -n rg-day16 --yes`.

## Check yourself

```quiz
? A nightly batch job can restart from checkpoints and must be as cheap as possible. Which purchasing option?
- Reserved Instances
- On-Demand
* Spot instances / Spot VMs
- Dedicated Hosts
> Fault-tolerant, interruptible work is the ideal Spot use case.

? A company is migrating Windows Server and SQL Server VMs and already owns licences with Software Assurance. What reduces the Azure bill most directly?
- Spot VMs
* Azure Hybrid Benefit
- Availability sets
- Premium SSD
> Azure Hybrid Benefit lets you use existing licences so you pay only base compute rates.

? Which AWS commitment covers EC2, Fargate and Lambda regardless of instance family or region?
- Standard Reserved Instances
- EC2 Instance Savings Plans
* Compute Savings Plans
- Spot blocks
> Compute Savings Plans are the most flexible commitment.
```

## Go deeper

- [EC2 instance types](https://aws.amazon.com/ec2/instance-types/)
- [Azure VM sizes](https://learn.microsoft.com/azure/virtual-machines/sizes/overview)
- [Savings Plans](https://docs.aws.amazon.com/savingsplans/latest/userguide/what-is-savings-plans.html)

---
day: 17
title: Auto scaling and self-healing compute
summary: Auto Scaling groups and VM Scale Sets, scaling policies, health checks and immutable images.
time: 2.5 h
aws: [EC2 Auto Scaling, Launch templates, ELB health checks, EC2 Image Builder]
azure: [Virtual Machine Scale Sets, Autoscale, Application Health extension, Azure Compute Gallery]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

Elasticity is the core economic argument for the cloud: scale out when busy, scale in when quiet, and replace unhealthy instances automatically. Most "highly available and cost-effective" exam answers involve an auto scaling group behind a load balancer across zones.

## Key concepts

- **AWS EC2 Auto Scaling group (ASG):** launch template + subnets in multiple AZs + min/desired/max + health checks (EC2 and ELB) + scaling policies. Mixed instances policy combines On-Demand and Spot across instance types.
- **Azure Virtual Machine Scale Sets:** **Flexible orchestration** (recommended; mixes VM sizes and Spot, spreads across zones and fault domains) vs Uniform. Autoscale rules from Azure Monitor metrics or schedules; the Application Health extension or LB probe feeds automatic instance repair.
- **Scaling policies:**
  - **Target tracking** (keep average CPU at 50%) – the default choice.
  - **Step/simple** scaling on alarms – for specific thresholds.
  - **Scheduled** – known peaks (Monday 9 a.m.).
  - **Predictive** scaling (AWS) / predictive autoscale (Azure) – learns daily and weekly patterns.
- **Lifecycle hooks / termination notifications** let you drain connections or copy logs before an instance goes away.
- **Golden images:** bake with EC2 Image Builder or Azure VM Image Builder, store in AMIs or Azure Compute Gallery; roll out with instance refresh / rolling upgrades.

## Architect's lens

- **Stateless instances only.** Session state goes to a cache or database, files to object storage or shared file systems. If an instance can't be killed at any time, it can't be auto-scaled.
- Set **cooldowns and warm-up** so you don't flap; scale out fast, scale in slowly.
- **Warm pools (AWS)** and standby pools (Azure) pre-initialise instances for apps with slow boot times.
- **Exam trap:** "instances are replaced repeatedly right after launch" → the ELB health check grace period is too short for app start-up.

## Hands-on lab

1. AWS: create a launch template and an ASG across two AZs with target tracking:
   ```bash
   aws ec2 create-launch-template --launch-template-name lt-day17 --launch-template-data '{
     "ImageId":"<AL2023_AMI>","InstanceType":"t4g.micro",
     "UserData":"'$(printf '#!/bin/bash\ndnf -y install nginx stress-ng\nsystemctl enable --now nginx\n' | base64 -w0)'"}'
   aws autoscaling create-auto-scaling-group --auto-scaling-group-name asg-day17 \
     --launch-template LaunchTemplateName=lt-day17 --min-size 1 --max-size 4 --desired-capacity 1 \
     --vpc-zone-identifier "<SUBNET_A>,<SUBNET_B>"
   aws autoscaling put-scaling-policy --auto-scaling-group-name asg-day17 --policy-name cpu50 \
     --policy-type TargetTrackingScaling \
     --target-tracking-configuration '{"PredefinedMetricSpecification":{"PredefinedMetricType":"ASGAverageCPUUtilization"},"TargetValue":50}'
   ```
   Connect with Session Manager, run `stress-ng --cpu 2 --timeout 600`, and watch the group scale out in the console.
2. Azure: create a Flexible scale set with autoscale:
   ```bash
   az group create -n rg-day17 -l australiaeast
   az vmss create -g rg-day17 -n vmss-day17 --image Ubuntu2404 --orchestration-mode Flexible \
     --instance-count 1 --vm-sku Standard_B2s --zones 1 2 3 --admin-username azureuser --generate-ssh-keys
   az monitor autoscale create -g rg-day17 --resource vmss-day17 --resource-type Microsoft.Compute/virtualMachineScaleSets \
     --name as-day17 --min-count 1 --max-count 4 --count 1
   az monitor autoscale rule create -g rg-day17 --autoscale-name as-day17 --condition "Percentage CPU > 60 avg 5m" --scale out 1
   az monitor autoscale rule create -g rg-day17 --autoscale-name as-day17 --condition "Percentage CPU < 25 avg 10m" --scale in 1
   ```
3. Cleanup: delete the ASG (`--force-delete`) and launch template; `az group delete -n rg-day17 --yes`.

## Check yourself

```quiz
? Which scaling policy should be your default for a web tier?
- Simple scaling
* Target tracking on a utilisation or request-count metric
- Manual scaling
- Scheduled scaling only
> Target tracking adjusts capacity continuously to hold a metric at a target, like a thermostat.

? Users lose their shopping carts whenever the group scales in. What is the right fix?
- Disable scale-in
- Enable sticky sessions only
* Store session state externally, for example in ElastiCache or Azure Managed Redis
- Use bigger instances
> Externalising state makes instances disposable; sticky sessions alone still lose data on scale-in.

? An application takes 8 minutes to initialise, so scale-out is too slow for sudden spikes. What helps on AWS?
- Lower the target utilisation to 5%
* A warm pool of pre-initialised instances, possibly with predictive scaling
- Use a Network Load Balancer
- Increase the cooldown
> Warm pools keep instances stopped or running in a ready state, so they join quickly.
```

## Go deeper

- [EC2 Auto Scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/what-is-amazon-ec2-auto-scaling.html)
- [Virtual Machine Scale Sets orchestration modes](https://learn.microsoft.com/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-orchestration-modes)
- [Azure autoscale best practices](https://learn.microsoft.com/azure/azure-monitor/autoscale/autoscale-best-practices)

---
day: 18
title: Containers - ECS, EKS, AKS and Container Apps
summary: Choosing between managed orchestrators, serverless containers and Kubernetes on both clouds.
time: 2.5 h
aws: [ECS, Fargate, EKS, EKS Auto Mode, ECR]
azure: [AKS, AKS Automatic, Azure Container Apps, Container Instances, ACR]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Most new application platforms are container-based. The architect's decision isn't "containers or not" but "how much orchestration do we want to own".

## Key concepts

| Level of control | AWS | Azure |
|---|---|---|
| Run one container, no orchestration | ECS task on Fargate (run-task) | Azure Container Instances |
| Opinionated serverless container platform | ECS on Fargate (services, ALB integration) | **Azure Container Apps** (KEDA scaling, Dapr, revisions, scale to zero) |
| Managed Kubernetes, you manage nodes | EKS with managed node groups / Karpenter | AKS with node pools |
| Managed Kubernetes, provider manages nodes | **EKS Auto Mode** | **AKS Automatic** |
| Image registry | ECR (scanning, replication) | ACR (geo-replication, tasks) |

- **Fargate** removes servers from ECS/EKS: you size tasks (vCPU/memory) and pay per second.
- **ECS concepts:** task definition (containers, CPU/memory, task role), service (desired count, ALB target group, deployments), cluster (Fargate and/or EC2 capacity providers).
- **Container Apps concepts:** environment (shared VNet and logs), app, revision (immutable version, traffic splitting), KEDA scale rules (HTTP, queue length, cron...).
- Note: **AWS App Runner** stopped accepting new customers in 2026 (maintenance). For new simple web containers on AWS, use ECS on Fargate behind an ALB, or Lambda.

## Architect's lens

- Default to the **least operational overhead that meets the requirements**: Container Apps or ECS/Fargate for most web APIs and workers; Kubernetes when you need its ecosystem (operators, service mesh, portability across clouds, a platform team).
- Kubernetes is an organisational commitment: upgrades every few months, add-ons, policy, cost management. Count the people, not just the pods.
- Container security: scan images in the registry, sign them, run as non-root, use workload identities (ECS task roles, EKS Pod Identity, AKS Workload Identity), private registries with private endpoints.
- **Exam trap:** "run containers without managing servers or clusters" → Fargate (AWS) or Container Apps/Container Instances (Azure), not EKS/AKS with node groups.

## Hands-on lab

1. Azure Container Apps (fastest path to a public HTTPS endpoint):
   ```bash
   az extension add --name containerapp --upgrade
   az group create -n rg-day18 -l australiaeast
   az containerapp up -g rg-day18 -n ca-hello --image mcr.microsoft.com/k8se/quickstart:latest \
     --ingress external --target-port 80 --location australiaeast
   az containerapp show -g rg-day18 -n ca-hello --query properties.configuration.ingress.fqdn -o tsv
   ```
   Then add a scale rule: `az containerapp update -g rg-day18 -n ca-hello --min-replicas 0 --max-replicas 5 --scale-rule-name http --scale-rule-type http --scale-rule-http-concurrency 20`.
2. AWS ECS on Fargate: in the console, **ECS → Clusters → Create** (Fargate), then a task definition with `public.ecr.aws/nginx/nginx:latest`, port 80, 0.25 vCPU/0.5 GB, and a service with an ALB. Browse the ALB DNS name.
3. Compare: time to first endpoint, number of resources created, and how you'd add a second revision with 10% traffic on each platform.
4. Cleanup: delete the ECS service, cluster and ALB; `az group delete -n rg-day18 --yes`.

**Project:** [Project 5 – Containers with CI/CD](../projects/p5.html) builds on this.

## Check yourself

```quiz
? A team wants to run HTTP microservices on Azure that scale to zero, support traffic splitting between versions, and need no cluster management. Which service?
- AKS Standard
* Azure Container Apps
- Azure Batch
- Virtual Machine Scale Sets
> Container Apps provides revisions, traffic splitting and KEDA-based scale-to-zero without cluster operations.

? On ECS, how should a container get permission to read from an S3 bucket?
- Put access keys in the image
- Use the EC2 instance role for all tasks
* Give the task definition a task IAM role
- Use a public bucket
> Task roles give each task its own least-privilege credentials.

? When is managed Kubernetes (EKS/AKS) the better choice than ECS or Container Apps?
- Whenever you run more than one container
* When you need the Kubernetes ecosystem, portability or a platform team's custom tooling
- When you want the least operational overhead
- When you need scale to zero
> Kubernetes adds power and portability at the cost of operational effort.
```

## Go deeper

- [Amazon ECS developer guide](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html)
- [Azure Container Apps overview](https://learn.microsoft.com/azure/container-apps/overview)
- [Choose an Azure container service](https://learn.microsoft.com/azure/architecture/guide/choose-azure-container-service)

---
day: 19
title: Serverless compute and PaaS web hosting
summary: Lambda versus Azure Functions, concurrency and cold starts, and App Service versus Elastic Beanstalk.
time: 2.5 h
aws: [Lambda, Lambda SnapStart, Provisioned concurrency, Elastic Beanstalk]
azure: [Azure Functions, Flex Consumption plan, App Service, Static Web Apps]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Serverless functions are the default glue of cloud architectures: event handlers, APIs, scheduled jobs. Knowing the limits (timeouts, concurrency, cold starts) separates a good design from a surprising bill or a timeout in production.

## Key concepts

| | AWS Lambda | Azure Functions |
|---|---|---|
| Max run time | 15 minutes | Flex Consumption and Premium: 30 min default, can be raised (unbounded); legacy Consumption: 10 min. HTTP-triggered responses must return within ~230 s |
| Scale unit | Concurrent executions (account quota, reserved and provisioned concurrency) | Instances per app (per-function scaling in Flex Consumption) |
| Cold start mitigation | Provisioned concurrency, SnapStart (Java, Python, .NET) | Always-ready instances (Flex Consumption), Premium pre-warmed instances |
| Networking | VPC attachment via Hyperplane ENIs | VNet integration (Flex Consumption, Premium, Dedicated) |
| Triggers | API Gateway, ALB, function URLs, SQS, SNS, EventBridge, S3, DynamoDB/Kinesis streams... | HTTP, Timer, Service Bus, Event Grid, Event Hubs, Blob, Cosmos DB change feed, Queue... |
| Stateful workflows | Step Functions (separate service) | Durable Functions (extension) |

- **Azure Functions plans:** **Flex Consumption** (recommended serverless plan for new apps: per-function scaling, VNet support, always-ready instances), Consumption (legacy), Premium (pre-warmed, longer runs), Dedicated (App Service plan), Container Apps hosting.
- **PaaS web hosting:** Azure **App Service** (web apps, slots, autoscale, easy auth) is a staple AZ-305 answer. AWS's closest equivalents are Elastic Beanstalk (managed EC2 + ALB + ASG) or containers on ECS.
- Azure **Static Web Apps** and AWS **Amplify Hosting** serve SPAs with built-in CI/CD.

## Architect's lens

- **Good fit:** event-driven, short, spiky, independent tasks. **Poor fit:** long-running CPU jobs, steady high throughput (containers can be cheaper), very latency-sensitive paths without provisioned capacity.
- **Concurrency is a shared resource.** One runaway function can exhaust the account's Lambda concurrency; use reserved concurrency to protect critical functions and to limit pressure on downstream databases.
- Lambda in a VPC talking to RDS: put **RDS Proxy** in between to pool connections.
- **Exam trap:** "processing takes 40 minutes" → not Lambda; use Fargate, AWS Batch or Step Functions to split the work.

## Hands-on lab

1. AWS: create a Python Lambda with a function URL:
   ```bash
   mkdir fn && cd fn && cat > app.py <<'EOF'
   import json, os
   def handler(event, context):
       return {"statusCode": 200, "body": json.dumps({"hello": "architect", "region": os.environ["AWS_REGION"]})}
   EOF
   zip fn.zip app.py
   aws iam create-role --role-name day19-lambda --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
   aws iam attach-role-policy --role-name day19-lambda --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
   aws lambda create-function --function-name day19 --runtime python3.13 --handler app.handler \
     --zip-file fileb://fn.zip --role arn:aws:iam::<ACCOUNT_ID>:role/day19-lambda
   aws lambda create-function-url-config --function-name day19 --auth-type AWS_IAM
   aws lambda invoke --function-name day19 out.json && cat out.json
   ```
2. Azure: create a Flex Consumption function app and deploy a sample HTTP function with Azure Functions Core Tools (`func init --python`, `func new --template "HTTP trigger" --name hello`, `func azure functionapp publish <APP>`):
   ```bash
   az group create -n rg-day19 -l australiaeast
   az storage account create -g rg-day19 -n stday19$RANDOM --sku Standard_LRS
   az functionapp create -g rg-day19 -n func-day19-$RANDOM --storage-account <STORAGE_NAME> \
     --flexconsumption-location australiaeast --runtime python --runtime-version 3.12
   ```
3. Note cold-start time on the first call vs the second on both platforms.
4. Cleanup: delete the Lambda, its URL config and role; `az group delete -n rg-day19 --yes`.

## Check yourself

```quiz
? A Lambda function in a VPC opens a new database connection per invocation and the RDS instance runs out of connections at peak. What fixes it?
- Increase the Lambda timeout
* Put RDS Proxy between Lambda and the database
- Move the function out of the VPC
- Use a larger Lambda memory size
> RDS Proxy pools and reuses connections across many concurrent invocations.

? Which Azure Functions plan is recommended for new serverless apps that need VNet integration and fast scaling?
- Consumption (legacy)
* Flex Consumption
- Free tier
- Dedicated only
> Flex Consumption combines pay-per-use with VNet integration, per-function scaling and always-ready instances.

? A video transcoding step takes about 45 minutes per file. What is the best AWS compute choice?
- Lambda with maximum memory
* AWS Batch or ECS on Fargate tasks triggered by an event
- API Gateway
- Lambda@Edge
> Lambda's 15-minute limit rules it out; containers or Batch suit long-running jobs.
```

## Go deeper

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Azure Functions hosting options](https://learn.microsoft.com/azure/azure-functions/functions-scale)
- [App Service overview](https://learn.microsoft.com/azure/app-service/overview)

---
day: 20
title: Choosing compute and batch processing
summary: A decision framework across VMs, containers and serverless, plus AWS Batch and Azure Batch, and the module review.
time: 2 h
aws: [AWS Batch, Elastic Beanstalk, Lightsail, Outposts]
azure: [Azure Batch, App Service, Container Apps jobs, Azure Local]
exams: [SAA-C03, AZ-305]
---

## Why it matters

"Which compute service would you choose and why?" is the most common architect interview question. A structured answer beats a favourite service every time.

## Decision framework

Ask in this order:

1. **Can it be SaaS or a managed service?** (Don't build email, search or identity yourself.)
2. **Is the work event-driven and short (< 15 min)?** → Lambda / Azure Functions.
3. **Is it a containerised web app or worker?** → ECS on Fargate / Azure Container Apps. Need Kubernetes features? → EKS / AKS.
4. **Is it a classic web app you want to host with minimum change?** → App Service (Azure) or Elastic Beanstalk / containers (AWS).
5. **Does it need OS-level control, special licensing, GPUs or a lift-and-shift?** → EC2 / Azure VMs with auto scaling.
6. **Is it big parallel batch (rendering, simulation, genomics)?** → AWS Batch / Azure Batch, usually on Spot.

| Signal in the requirement | AWS answer | Azure answer |
|---|---|---|
| "Lift and shift, minimal changes" | EC2 (+ Application Migration Service) | Azure VMs (+ Azure Migrate) |
| "Least operational overhead for a web API" | Lambda + API Gateway, or ECS Fargate | Functions, Container Apps, App Service |
| "Thousands of parallel jobs, cost-sensitive" | AWS Batch on Spot | Azure Batch with Spot VMs |
| "Simple small site, fixed monthly price" | Lightsail | App Service Free/Basic, Static Web Apps |
| "Must run on-premises with cloud APIs" | Outposts, ECS/EKS Anywhere | Azure Local, Arc-enabled Kubernetes |
| "Event-driven, unpredictable" | Lambda | Functions (Flex Consumption) |

Your own Lightsail server (where this site runs) is a good example of the "simple, fixed price" choice: one VM with predictable cost, perfect for a personal site, not for a multi-AZ enterprise workload.

## Batch processing in brief

- **AWS Batch:** compute environments (EC2, Spot, Fargate), job queues with priorities, job definitions, array jobs. Combine with Step Functions for pipelines.
- **Azure Batch:** pools of VMs (dedicated or Spot), jobs and tasks, auto-scaling formulas. For containerised event-driven jobs, Container Apps **jobs** are often simpler.

## Hands-on lab: design drill

For each scenario, write the service on each cloud, one reason, and one trade-off:

1. Image thumbnails created when users upload photos.
2. A legacy .NET Framework 4.8 web app with a SQL Server back end, to be moved in 6 weeks.
3. A machine-learning team running 2,000 simulation jobs every night.
4. A public REST API with 50 requests per second steady, rising to 2,000 during sales.
5. A SaaS product team that wants to run the same platform on AWS and Azure.

Compare your answers with the suggested ones in the quiz explanations and in the [AWS–Azure service map](../cheatsheet.html).

## Module review

Rebuild yesterday's function or today's design in IaC (CloudFormation/CDK or Bicep/Terraform). If it takes more than an hour, that's a sign to practise IaC more in Module 8.

## Check yourself

```quiz
? Users upload photos and need thumbnails created within seconds. Which design is simplest and cheapest?
* Object storage event → function (S3 event → Lambda, or Blob/Event Grid → Azure Functions)
- A fleet of VMs polling the bucket every minute
- A Kubernetes cluster with a cron job
- AWS Batch with Spot
> Event-driven serverless matches bursty, short tasks and costs nothing when idle.

? A legacy .NET Framework 4.8 app must move to Azure quickly with minimal code change. Which target is usually best?
- Azure Functions
- Azure Container Apps with Linux containers
* App Service (Windows) or Azure VMs
- AKS with Linux nodes
> .NET Framework needs Windows; App Service for Windows or a VM is the low-change path.

? 2,000 independent simulation jobs run every night and can tolerate interruption. Which is the most cost-effective?
- Reserved VMs sized for the peak
* AWS Batch or Azure Batch on Spot capacity
- Lambda with provisioned concurrency
- App Service Premium
> Batch services schedule large parallel workloads, and Spot makes them cheap.
```

## Go deeper

- [Azure compute decision tree](https://learn.microsoft.com/azure/architecture/guide/technology-choices/compute-decision-tree)
- [AWS Batch](https://docs.aws.amazon.com/batch/latest/userguide/what-is-batch.html)
- [Choosing an AWS compute service](https://docs.aws.amazon.com/decision-guides/latest/compute-on-aws-how-to-choose/choosing-aws-compute-service.html)
