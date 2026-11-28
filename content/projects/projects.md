---
id: p1
title: Static website on both clouds with CDN, HTTPS and IaC
summary: Host the same static site on S3 + CloudFront and on Azure Storage + Front Door, deployed from code and a pipeline.
after_day: 5
effort: 4–6 h
level: Starter
aws: [S3, CloudFront, Origin Access Control, ACM, Route 53, CloudFormation]
azure: [Storage static website, Front Door, Bicep]
---

## Scenario

A marketing team wants a fast, secure, cheap static site for a product launch, reachable worldwide, with HTTPS on a custom domain. Leadership wants to see it working on both clouds before choosing one.

## Requirements

- Content stored privately; only the CDN can read it.
- HTTPS everywhere, HTTP redirects to HTTPS, TLS 1.2+.
- Everything created from IaC; a pipeline deploys content on every push.
- Monthly cost under USD 5 at low traffic.

## Reference architecture

- **AWS:** private S3 bucket (Block Public Access on) → CloudFront distribution with **Origin Access Control** and a bucket policy that only allows that distribution → ACM certificate (in `us-east-1`, required for CloudFront) → Route 53 alias record (optional).
- **Azure:** Storage account with the static website feature → Front Door Standard with the `$web` endpoint as origin → managed certificate on a custom domain (optional). (For a fully private origin use Front Door Premium with Private Link to a blob origin.)

## Milestones

1. Build a small site (or use this learning site's `site/` folder as content).
2. Write `aws/site.yaml` (CloudFormation) with the bucket, OAC, distribution and bucket policy. Deploy and upload with `aws s3 sync`.
3. Write `azure/site.bicep` with the storage account and Front Door profile, endpoint, origin group, origin and route. Enable static website with `az storage blob service-properties update --static-website --index-document index.html`.
4. Add the GitHub Actions workflow from day 38 using OIDC to sync content to both and invalidate the CloudFront cache (`aws cloudfront create-invalidation --paths "/*"`).
5. Test: direct S3 URL returns 403; CloudFront URL works; HTTP redirects to HTTPS.

## Acceptance criteria

- [ ] `aws s3api get-public-access-block` shows all four settings true.
- [ ] Pipeline run deploys both sites with no stored secrets.
- [ ] A Lighthouse run scores ≥ 90 for performance on both URLs.
- [ ] README has an architecture diagram for each cloud and a cost estimate.

## Stretch goals

- Add AWS WAF / Front Door WAF with a rate-limit rule.
- Add security headers (CloudFront response headers policy / Front Door rule set).
- Use one Route 53 or Azure DNS zone with weighted records across both clouds.

## Cost and cleanup

Near zero at low traffic. Delete the CloudFormation stack (empty the bucket first) and the resource group.

---
id: p2
title: Secure, highly available three-tier web app on AWS
summary: A classic VPC, ALB, Auto Scaling and Multi-AZ RDS design built with IaC, the backbone of SAA-C03.
after_day: 17
effort: 8–10 h
level: Core
aws: [VPC, ALB, EC2 Auto Scaling, RDS Multi-AZ, Secrets Manager, Systems Manager, CloudWatch, AWS WAF]
azure: []
---

## Scenario

An internal HR application must move from a single on-prem server to AWS with high availability, no public SSH, and encrypted data, without rewriting the app.

## Requirements

- Survive the loss of one AZ with no manual action.
- Only the load balancer is internet-facing; app and database in private subnets.
- No SSH keys or bastion hosts: admin access through Session Manager.
- Database credentials in Secrets Manager, rotated automatically.
- Scale out when average CPU > 50%; minimum 2 instances.

## Reference architecture

VPC across 2–3 AZs: public subnets (ALB, NAT gateways), private app subnets (ASG of EC2 instances with an instance profile), private data subnets (RDS PostgreSQL Multi-AZ). Security groups chain ALB → app → DB. VPC endpoints for SSM, Secrets Manager, CloudWatch Logs and S3. AWS WAF on the ALB. CloudWatch alarms and a dashboard.

## Milestones

1. IaC: choose CDK (TypeScript or Python) or Terraform. Create the VPC with `maxAzs: 2` and one NAT gateway per AZ.
2. RDS PostgreSQL Multi-AZ with `manageMasterUserPassword` (Secrets Manager-managed credentials), encrypted with a KMS CMK, deletion protection on in "prod".
3. Launch template with user data that installs a sample app (for example a small Flask or Node app that reads the secret and queries the DB), instance profile with least-privilege access to that secret.
4. ALB with HTTPS listener (ACM certificate), HTTP → HTTPS redirect, health check on `/healthz`.
5. ASG with target tracking at 50% CPU, min 2, max 6, across private subnets.
6. Observability: ALB 5xx alarm, target response time alarm, RDS CPU and free storage alarms; a dashboard.
7. Resilience test: stop all instances in one AZ (or use FIS on day 45) and watch recovery. Trigger an RDS failover with `aws rds reboot-db-instance --force-failover` and time it.

## Acceptance criteria

- [ ] No security group allows 0.0.0.0/0 except the ALB on 443/80.
- [ ] `aws ssm start-session` works; port 22 is closed everywhere.
- [ ] RDS failover completes and the app recovers without config changes.
- [ ] `cdk destroy` / `terraform destroy` removes everything.

## Stretch goals

- Replace EC2 with ECS on Fargate.
- Add ElastiCache (Valkey) for sessions.
- Add CloudFront in front of the ALB with the ALB locked to CloudFront.

## Cost and cleanup

The NAT gateways, ALB and Multi-AZ RDS cost a few dollars per day. Build, test and destroy in one sitting, or use one NAT gateway and a single-AZ DB while developing.

---
id: p3
title: Azure hub-and-spoke network with firewall and private endpoints
summary: Build an enterprise-style Azure network with Bicep: hub firewall, Bastion, spokes, private endpoints and private DNS.
after_day: 15
effort: 6–8 h
level: Core
aws: []
azure: [Virtual Network, Azure Firewall, Azure Bastion, Private Endpoint, Private DNS zones, Route tables, VNet flow logs]
---

## Scenario

A bank's platform team needs a reusable network foundation: all spoke traffic inspected centrally, no public endpoints on PaaS services, and admins connect without public IPs.

## Requirements

- Hub VNet with Azure Firewall (Basic or Standard SKU), Azure Bastion and a subnet reserved for a VPN/ExpressRoute gateway.
- Two spokes (app, data) peered to the hub; spoke-to-spoke and internet egress forced through the firewall with UDRs.
- A storage account and an Azure SQL Database reachable only via private endpoints; private DNS zones linked centrally.
- Everything in Bicep modules with parameters per environment.

## Reference architecture

`vnet-hub (10.0.0.0/16)`: `AzureFirewallSubnet`, `AzureBastionSubnet`, `GatewaySubnet`. `vnet-spoke-app (10.1.0.0/16)` and `vnet-spoke-data (10.2.0.0/16)`. Route table on spoke subnets: `0.0.0.0/0 → firewall private IP`, `10.0.0.0/8 → firewall private IP`. Firewall policy with network rules (app → data on 1433) and application rules (allow `*.ubuntu.com`, `packages.microsoft.com`). Private DNS zones `privatelink.blob.core.windows.net` and `privatelink.database.windows.net` linked to all VNets.

## Milestones

1. Bicep modules: `hub.bicep`, `spoke.bicep`, `peering.bicep`, `firewall.bicep`, `privateEndpoint.bicep`. Consider Azure Verified Modules.
2. Deploy hub and spokes; verify effective routes on a spoke VM NIC (`az network nic show-effective-route-table`).
3. Deploy a test VM in each spoke (no public IP), connect via Bastion.
4. Deploy storage and SQL with `publicNetworkAccess: 'Disabled'` and private endpoints in the data spoke.
5. From the app VM: `nslookup <account>.blob.core.windows.net` resolves to a 10.2.x.x address; `curl` to the internet only works for allowed FQDNs.
6. Enable VNet flow logs and firewall diagnostic logs to Log Analytics; query denied flows with KQL.

## Acceptance criteria

- [ ] No public IPs except the firewall and Bastion.
- [ ] Spoke-to-spoke traffic appears in firewall logs.
- [ ] Private endpoints resolve to private IPs from both spokes.
- [ ] `what-if` shows no changes on a second deployment (idempotent).

## Stretch goals

- Replace manual peering with Azure Virtual Network Manager connectivity configurations.
- Rebuild the same topology with Virtual WAN and compare.
- Add Azure Policy: deny public IPs in spokes; deny storage accounts with public network access.

## Cost and cleanup

Azure Firewall and Bastion bill hourly (the firewall is the expensive part). Deploy, test and delete the resource groups the same day.

---
id: p4
title: Serverless, event-driven order pipeline on both clouds
summary: API → function → queue → function → NoSQL, with retries, DLQs, idempotency and tracing, built on AWS and Azure.
after_day: 34
effort: 8–12 h
level: Core
aws: [API Gateway HTTP API, Lambda, SQS, DynamoDB, EventBridge, Step Functions, X-Ray]
azure: [API Management, Azure Functions (Flex Consumption), Service Bus, Cosmos DB, Event Grid, Application Insights]
---

## Scenario

An online store needs an order intake API that never loses an order during traffic spikes and lets new consumers (email, analytics) subscribe without changing the API.

## Requirements

- `POST /orders` returns `202 Accepted` within 200 ms with an order ID.
- Orders are queued and processed asynchronously; poison messages go to a DLQ with an alarm.
- Processing is idempotent (resubmitting the same `Idempotency-Key` creates one order).
- An `OrderPlaced` event is published for other consumers.
- End-to-end tracing across all components.

## Reference architecture

- **AWS:** HTTP API → Lambda `accept` (validates, writes idempotency record with a conditional put, sends to SQS) → SQS (DLQ after 3 receives) → Lambda `process` (writes order to DynamoDB, puts `OrderPlaced` on EventBridge) → rules to SQS queues for `email` and `analytics`. X-Ray / Application Signals tracing.
- **Azure:** APIM (Consumption) → Function `accept` → Service Bus queue (dead-lettering) → Function `process` → Cosmos DB (partition key `/customerId`) → Event Grid custom topic → subscriptions for `email` and `analytics`. Application Insights distributed tracing.

## Milestones

1. Write the two functions in one language (Python or TypeScript), with the business logic in a shared module and thin adapters per cloud.
2. AWS with SAM or CDK; Azure with Bicep or `azd`.
3. Idempotency: DynamoDB conditional write on `pk = IDEMP#<key>`; Cosmos DB create with the key as `id` (conflict = duplicate).
4. Load test both endpoints at 200 rps for 5 minutes (k6, Artillery or Azure Load Testing). Watch queue depth and function concurrency.
5. Break it: make `process` fail for orders with `total > 9999` and confirm they land in the DLQ and fire an alarm.
6. Add a Step Functions / Durable Functions version of `process` with a payment step and compensation (day 34).

## Acceptance criteria

- [ ] No orders lost during the load test (count in DB = accepted count).
- [ ] Duplicate submissions create one order.
- [ ] DLQ alarm fires for poison messages.
- [ ] Trace view shows API → function → queue → function → database.

## Stretch goals

- Add a WebSocket or SignalR notification when the order is processed.
- Add a CQRS read model (DynamoDB stream / Cosmos change feed → search index).
- Write an ADR comparing the AWS and Azure implementations.

## Cost and cleanup

Cents at test volumes; APIM Consumption and Cosmos DB serverless bill per use. Delete stacks and resource groups afterwards.

---
id: p5
title: Containerised microservice with CI/CD to ECS Fargate and Azure Container Apps
summary: One container image, two platforms, a GitHub Actions pipeline with OIDC, image scanning and canary releases.
after_day: 38
effort: 8–10 h
level: Core
aws: [ECR, ECS on Fargate, ALB, CodeDeploy blue/green, Secrets Manager]
azure: [Azure Container Registry, Azure Container Apps, Key Vault, Managed identity]
---

## Scenario

A product team wants a paved road: push to `main`, the service is built once, scanned, and released safely to both clouds with automatic rollback.

## Requirements

- A small HTTP API (any language) with `/healthz` and `/version`, packaged as a non-root container.
- Image built once, tagged with the commit SHA, pushed to ECR and ACR, and scanned; the build fails on critical vulnerabilities.
- Deploy to ECS Fargate (behind an ALB) and to Container Apps with 10% canary traffic, then 100%.
- Secrets from Secrets Manager / Key Vault via task role / managed identity. No secrets in the pipeline.

## Milestones

1. Dockerfile with a multi-stage build and a distroless or slim base image.
2. GitHub Actions: build → test → scan (Trivy or the registry scanners) → push to both registries (OIDC login to each).
3. AWS: ECS service with CodeDeploy blue/green (`CodeDeployDefault.ECSCanary10Percent5Minutes`) and alarm-based rollback; or ECS rolling deployment with the deployment circuit breaker.
4. Azure: Container Apps in multiple-revision mode; the pipeline creates a new revision, assigns 10% traffic, runs a smoke test, then shifts to 100%:
   ```bash
   az containerapp ingress traffic set -g <RG> -n <APP> --revision-weight <OLD>=90 <NEW>=10
   ```
5. Add a deliberate bug behind an env var and prove the rollback works on both.

## Acceptance criteria

- [ ] The same image digest runs on both clouds.
- [ ] A failing smoke test or alarm stops the rollout automatically.
- [ ] Containers run as non-root with read-only file systems where possible.
- [ ] The README explains the release flow with a diagram.

## Stretch goals

- Add EKS or AKS as a third target with Argo Rollouts.
- Sign images (cosign / Notation) and verify signatures at deploy time.
- Add OpenTelemetry tracing to both platforms.

## Cost and cleanup

ALB and Fargate tasks cost a little per hour; Container Apps can scale to zero. Delete services, registries and clusters afterwards.

---
id: p6
title: Landing zone guardrails, observability and cost controls
summary: Stand up a mini landing zone on each cloud with organisation structure, guardrails, central logging and budgets.
after_day: 40
effort: 6–8 h
level: Advanced
aws: [Organizations, Control Tower or SCPs, AWS Config, CloudTrail, Security Hub, Budgets, Cost Anomaly Detection]
azure: [Management groups, Azure Policy initiatives, Log Analytics, Defender for Cloud, Cost Management budgets]
---

## Scenario

A growing company has five teams creating cloud resources ad hoc. The CTO wants guardrails, one place to see security findings and logs, and alerts before costs surprise anyone.

## Requirements

- Account/subscription structure separating security, shared services, production and non-production.
- Preventive guardrails: regions limited to Australia, no public storage, no disabling of logging.
- Detective guardrails: encryption, tagging, open security groups/NSGs.
- Central audit logs and security findings, retained for a year.
- Budgets per team with alerts at 50/80/100%, plus anomaly detection.

## Milestones

1. **AWS:** set up Control Tower (or Organizations + SCPs if you prefer a lighter setup) with Security and Sandbox OUs; enable an org CloudTrail to the log archive account; delegated admin for Security Hub and GuardDuty; Config conformance pack (operational best practices); budgets per account; Cost Anomaly Detection monitor.
2. **Azure:** management groups (Platform, Landing Zones/Corp, Landing Zones/Online, Sandbox); assign the Microsoft cloud security benchmark initiative and custom policies (allowed locations, require `costCentre` tag with inherit from resource group, deny storage with public access); diagnostic settings via `deployIfNotExists` to a central workspace; Defender for Cloud foundational CSPM; budgets per subscription.
3. Write the guardrails as code (SCP JSON + Config in CloudFormation; policy definitions/assignments in Bicep or Terraform).
4. Prove it: try to create a resource in `us-east-1`/`eastus`, a public bucket/container and an untagged resource; screenshot the denials and the compliance dashboards.

## Acceptance criteria

- [ ] Guardrails deploy from a pipeline and are documented in a table (control, type, scope, effect).
- [ ] One dashboard per cloud shows compliance and security findings.
- [ ] Budget alerts arrive by email.
- [ ] A one-page "how a new team gets an environment" runbook exists.

## Stretch goals

- Account vending with Control Tower Account Factory (or AFT) and Azure subscription vending modules.
- Federate IAM Identity Center with Entra ID (day 44).
- FinOps report from CUR + Athena and Azure cost exports, showing cost per team.

## Cost and cleanup

Control Tower and Config incur small ongoing charges; Defender paid plans are optional. Decommission what you don't keep, especially Config recorders and paid Defender plans.

---
id: p7
title: Multi-region disaster recovery drill
summary: Turn Project 2 or 4 into a warm-standby design across Sydney and Melbourne (or Australia East and Southeast), then fail over and measure RTO and RPO.
after_day: 42
effort: 8–10 h
level: Advanced
aws: [Aurora Global Database or DynamoDB global tables, Route 53 failover or ARC, AWS Backup, S3 replication]
azure: [Azure SQL failover groups or Cosmos DB multi-region, Front Door, GZRS, Azure Backup, Site Recovery]
---

## Scenario

The business has agreed an RPO of 1 minute and an RTO of 30 minutes for regional failure. Prove it with a real drill.

## Requirements

- Primary region and DR region in Australia.
- Data replicated continuously; app tier pre-deployed at minimum size in DR (warm standby).
- Global traffic routing with health checks.
- A written runbook and a measured drill: start time, detection, decision, failover, validation, end time.

## Milestones

1. Choose your base: Project 2 (AWS 3-tier) or Project 4 (serverless). For Azure, use App Service + Azure SQL or Functions + Cosmos DB.
2. **Data:** Aurora Global Database (or DynamoDB global tables) / Azure SQL failover group (or Cosmos DB with a second region); S3 CRR / GZRS for files.
3. **Compute:** deploy the same IaC to the DR region with smaller capacity.
4. **Routing:** Route 53 failover records with health checks (or ARC routing controls) / Front Door origin group with priority.
5. **Drill:** generate writes continuously (a script inserting a row per second with a timestamp), then simulate a regional failure (block the primary's health check or stop the app), fail over, and measure:
   - RPO = last timestamp written in primary vs first missing timestamp in DR.
   - RTO = time from failure to successful writes in DR.
6. **Fail back** and document what was manual.

## Acceptance criteria

- [ ] Measured RPO and RTO recorded and compared with targets.
- [ ] Runbook with roles, steps and commands.
- [ ] A list of improvements (automation, monitoring, capacity).

## Stretch goals

- Use Aurora Global Database managed switchover (planned) vs failover (unplanned) and compare data loss.
- Run the drill using AWS FIS / Chaos Studio.
- Add AWS Backup Vault Lock / Azure immutable vault for ransomware recovery.

## Cost and cleanup

Global databases and duplicate stacks double some costs while running. Do the drill in one or two sessions and tear down.

---
id: p8
title: Capstone - multi-cloud solution architecture design package
summary: Produce a complete, interview-ready design for a realistic client brief, covering both clouds, and present it in 15 minutes.
after_day: 50
effort: 10–15 h
level: Capstone
aws: [Your choice]
azure: [Your choice]
---

## Scenario (choose one)

1. **Telehealth platform for Australia and the Philippines:** video consults, e-prescriptions, patient records with strict privacy (Australian Privacy Act, Philippine Data Privacy Act), 99.95% availability, clinicians on Microsoft 365.
2. **Logistics tracking SaaS:** 50,000 trucks sending GPS every 10 s, customer dashboards, ETA predictions with ML, multi-tenant, sold to enterprises that require their data in-country.
3. **Your own:** a system from your work, anonymised.

## Deliverables

1. **Design document** (6–10 pages) following the day-46 template: context, NFR table, constraints, 2–3 options with trade-off table, recommendation.
2. **Diagrams:** C4 context and container; deployment diagrams for AWS **and** Azure (or a justified split across both).
3. **At least five ADRs**, including primary cloud choice and data store choices.
4. **Security design:** identity model, network isolation, encryption and key management, threat model (STRIDE table for the main data flows).
5. **Resilience design:** HA approach, DR strategy with RTO/RPO, backup and test plan.
6. **Operations:** observability, CI/CD, IaC structure, guardrails.
7. **Cost estimate:** both calculators, three traffic scenarios, top savings levers.
8. **Proof of concept:** one risky part built for real (for example the ingestion path or the RAG search) with IaC.
9. **15-minute presentation** (slides) and a recording of yourself presenting it.

## Assessment rubric

| Criterion | Excellent (5) |
|---|---|
| Requirements | NFRs are measurable and every design choice traces to one |
| Options and trade-offs | Real alternatives compared honestly, including cost |
| Security | Least privilege, private by default, keys and secrets handled, threats addressed |
| Resilience | Targets stated and achieved by design; testing planned |
| Operability | Clear deploy, monitor and govern story; IaC structure sensible |
| Cost | Estimate with assumptions and levers |
| Communication | A non-technical executive and a senior engineer both understand it |

## Portfolio tip

Publish the design package (without secrets or employer details) in a public GitHub repo with a polished README. Link it on your CV and LinkedIn. It's the strongest evidence you can bring to a solution architect interview.
