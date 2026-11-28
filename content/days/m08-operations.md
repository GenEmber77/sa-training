---
day: 36
title: Observability - metrics, logs, traces and alerts
summary: CloudWatch, X-Ray and CloudTrail versus Azure Monitor, Log Analytics, Application Insights and the Activity log.
time: 2.5 h
aws: [CloudWatch, CloudWatch Logs Insights, X-Ray, Application Signals, CloudTrail]
azure: [Azure Monitor, Log Analytics (KQL), Application Insights, Activity log, Diagnostic settings]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

You can't operate what you can't see. AZ-305 opens with "recommend a logging solution, a solution for routing logs, and a monitoring solution". Operational Excellence is a pillar on both frameworks.

## Key concepts

| Signal | AWS | Azure |
|---|---|---|
| Metrics | CloudWatch metrics (namespaces, dimensions), metric math, anomaly detection | Azure Monitor metrics, metrics explorer |
| Logs | CloudWatch Logs (log groups, retention, subscription filters), Logs Insights queries | **Log Analytics workspaces**, KQL queries |
| Getting platform logs out of resources | Service-specific log delivery (VPC Flow Logs, ALB access logs to S3, ...) | **Diagnostic settings** per resource → workspace, storage, Event Hubs |
| Agent on VMs | CloudWatch agent (and SSM) | **Azure Monitor Agent** + data collection rules |
| Traces / APM | X-Ray, CloudWatch Application Signals (OpenTelemetry) | **Application Insights** (OpenTelemetry distro) |
| Control-plane audit | CloudTrail (management + data events) | Activity log (+ Entra sign-in and audit logs) |
| Alerts | CloudWatch alarms (static, anomaly, composite) → SNS | Alert rules (metric, log, activity log) → **action groups** |
| Dashboards | CloudWatch dashboards, Managed Grafana | Workbooks, dashboards, Managed Grafana |
| Synthetic checks | CloudWatch Synthetics canaries | Application Insights availability tests |

- **Golden signals:** latency, traffic, errors, saturation. Alert on symptoms users feel (error rate, p99 latency) rather than every CPU spike.
- **Centralise:** AWS cross-account observability (a monitoring account), org CloudTrail to a log archive account. Azure: a central Log Analytics workspace per region or per environment, diagnostic settings enforced by Azure Policy (`DeployIfNotExists`).
- **Cost:** logs are often the surprise bill. Set retention, filter noisy logs at source, use cheaper log tiers (CloudWatch Logs Infrequent Access; Log Analytics Basic/Auxiliary logs), and archive to object storage.

## Architect's lens

- Define **SLOs** (for example 99.9% of requests under 300 ms over 30 days) and alert on error-budget burn rate, not raw thresholds.
- Use **structured JSON logs** with a correlation ID passed through every service; tracing ties it together.
- **Exam trap:** "audit who deleted a resource" → CloudTrail / Activity log. "Collect application performance data and dependencies" → X-Ray/Application Signals / Application Insights.

## Hands-on lab

1. AWS: query Lambda logs and create an alarm:
   ```bash
   aws logs start-query --log-group-name /aws/lambda/day19 --start-time $(date -d '-1 hour' +%s) --end-time $(date +%s) \
     --query-string 'fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc | limit 20'
   aws cloudwatch put-metric-alarm --alarm-name day36-lambda-errors --namespace AWS/Lambda --metric-name Errors \
     --dimensions Name=FunctionName,Value=day19 --statistic Sum --period 300 --evaluation-periods 1 \
     --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold --alarm-actions <SNS_TOPIC_ARN>
   ```
2. Azure: create a workspace, send a storage account's logs to it, and query with KQL:
   ```bash
   az group create -n rg-day36 -l australiaeast
   az monitor log-analytics workspace create -g rg-day36 -n log-day36
   az monitor diagnostic-settings create --name to-law --resource <STORAGE_ACCOUNT_ID>/blobServices/default \
     --workspace $(az monitor log-analytics workspace show -g rg-day36 -n log-day36 --query id -o tsv) \
     --logs '[{"category":"StorageRead","enabled":true},{"category":"StorageWrite","enabled":true}]'
   ```
   After some blob operations, run in the workspace: `StorageBlobLogs | summarize count() by OperationName, bin(TimeGenerated, 5m)`.
3. Write two SLOs for the app you used on day 4 and the alert you'd set for each.
4. Cleanup: delete the alarm and `rg-day36`.

## Check yourself

```quiz
? How do you send an Azure resource's platform logs to a Log Analytics workspace?
- Install the Azure Monitor Agent on the resource
* Create a diagnostic setting on the resource (enforce it at scale with Azure Policy)
- Enable the Activity log
- Use Application Insights
> Diagnostic settings route resource logs and metrics to workspaces, storage or Event Hubs.

? Which AWS service records who called DeleteBucket and when?
- CloudWatch metrics
* AWS CloudTrail
- AWS X-Ray
- VPC Flow Logs
> CloudTrail records API calls, including the identity, time and source IP.

? Log costs are growing fast. Which is NOT a good mitigation?
- Set retention periods on log groups/workspaces
- Use lower-cost log tiers for verbose logs
* Turn off all logging in production
- Filter noisy logs at the source
> Reduce and tier logs, but don't fly blind in production.
```

## Go deeper

- [Amazon CloudWatch](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html)
- [Azure Monitor overview](https://learn.microsoft.com/azure/azure-monitor/overview)
- [KQL quick reference](https://learn.microsoft.com/kusto/query/kql-quick-reference)

---
day: 37
title: Infrastructure as Code at scale
summary: Modules, multi-account and multi-subscription deployment, drift, policy-as-code and Terraform across both clouds.
time: 2.5 h
aws: [CloudFormation StackSets, CDK, Service Catalog]
azure: [Bicep modules, Template Specs, Deployment Stacks, Azure Verified Modules]
exams: [SAA-C03, AZ-305]
---

## Why it matters

On day 5 you deployed one stack. Enterprises deploy hundreds of environments. The architect designs how templates are structured, versioned, tested and rolled out so teams move fast without breaking guardrails.

## Key concepts

- **Modules / constructs:** reusable building blocks (a VPC, a hardened storage account). Azure Verified Modules (AVM) and AWS CDK L2/L3 constructs, Terraform registry modules.
- **Multi-account / multi-region rollout:** CloudFormation **StackSets** (with service-managed permissions through Organizations, auto-deploy to new accounts) ↔ Bicep deployments at management group/subscription scope, **Deployment Stacks** (manage a set of resources as a unit with deny settings), Terraform workspaces/pipelines.
- **Self-service catalogues:** AWS **Service Catalog** products; Azure **Template Specs** shared through RBAC, or a platform engineering portal (Backstage).
- **Policy as code:** cfn-guard, CloudFormation Hooks, AWS Config rules; Azure Policy, PSRule for Azure; Checkov/tfsec/OPA for Terraform.
- **Testing:** lint (`cfn-lint`, `bicep lint`), validate, preview (change sets / what-if / plan), deploy to ephemeral environments, then promote.

## Terraform across both clouds

```hcl
terraform {
  required_providers {
    aws     = { source = "hashicorp/aws",     version = "~> 6.0" }
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
  backend "s3" { bucket = "<STATE_BUCKET>", key = "multicloud/day37.tfstate", region = "ap-southeast-2", use_lockfile = true }
}
provider "aws" { region = "ap-southeast-2" }
provider "azurerm" { features {} }

resource "aws_s3_bucket" "logs" { bucket_prefix = "day37-logs-" }
resource "azurerm_resource_group" "rg" { name = "rg-day37", location = "australiaeast" }
resource "azurerm_storage_account" "logs" {
  name                     = "stday37${substr(md5(azurerm_resource_group.rg.id), 0, 8)}"
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "ZRS"
  min_tls_version          = "TLS1_2"
  allow_nested_items_to_be_public = false
}
```

Terraform is cloud-agnostic as a **tool**, not as a **template**: each provider's resources are different. You still need to know each cloud.

## Architect's lens

- **Layer your IaC:** foundation (org, networks, identity) → shared platform (clusters, logging) → application stacks. Different owners, different change cadence, different pipelines.
- Keep **state small** and split by blast radius; one giant state file means one mistake can touch everything.
- Prevent drift: deny manual changes in production (SCPs, Deployment Stack deny settings, PIM-only write access) and run scheduled drift detection.

## Hands-on lab

1. Run the Terraform above (`terraform init`, `plan`, `apply`), then change `account_replication_type` to `GRS` and read the plan carefully: is it an update or a replacement?
2. Convert your day-5 Bicep file into a **module** and call it twice from a parent template with different parameters. Publish the parent as a Template Spec:
   ```bash
   az ts create -g rg-day37 -n storage-baseline -v 1.0 -f main.bicep -l australiaeast
   ```
3. Create a Deployment Stack that denies deletes:
   ```bash
   az stack group create -g rg-day37 -n stack-day37 --template-file main.bicep \
     --action-on-unmanage deleteAll --deny-settings-mode denyDelete
   ```
   Try deleting a storage account in the stack from the portal.
4. Cleanup: `az stack group delete -g rg-day37 -n stack-day37 --action-on-unmanage deleteAll`, `terraform destroy`.

## Check yourself

```quiz
? A security baseline (CloudTrail, Config rules, IAM roles) must deploy automatically to every new AWS account in an OU. What do you use?
- A CloudFormation stack in the management account
* CloudFormation StackSets with service-managed permissions and automatic deployment
- AWS Service Catalog only
- An EC2 instance running scripts
> StackSets integrated with Organizations deploy to new accounts in targeted OUs automatically.

? On Azure, how can you stop anyone deleting resources that a template deployed, while still letting the pipeline manage them?
- Use a resource lock on each resource manually
* Use a Deployment Stack with deny settings (denyDelete) and exclude the pipeline identity
- Use Azure Blueprints
- Use a management group
> Deployment Stacks manage resources as a unit and apply deny assignments to them.

? Why split Terraform state into several smaller states?
- Terraform can't handle large states
* To limit blast radius and let teams change their layer independently
- To save storage cost
- Because providers require it
> Smaller states reduce the impact of mistakes and lock contention between teams.
```

## Go deeper

- [CloudFormation StackSets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/what-is-cfnstacksets.html)
- [Azure Verified Modules](https://azure.github.io/Azure-Verified-Modules/)
- [Terraform on Azure](https://learn.microsoft.com/azure/developer/terraform/overview)

---
day: 38
title: CI/CD and deployment strategies
summary: CodePipeline and GitHub Actions to both clouds, and blue/green, canary and rolling deployments on each platform.
time: 2.5 h
aws: [CodePipeline, CodeBuild, CodeDeploy, ECR, Lambda aliases]
azure: [Azure DevOps Pipelines, GitHub Actions, App Service deployment slots, Container Apps revisions]
exams: [SAA-C03, AZ-305]
---

## Why it matters

AZ-305 asks you to "recommend an automated deployment solution for applications"; SAA-C03 asks how to release with minimal downtime. Architects decide the release strategy because it shapes the infrastructure (two environments, traffic shifting, database migrations).

## Deployment strategies

| Strategy | How | AWS building blocks | Azure building blocks |
|---|---|---|---|
| **Rolling** | Replace instances in batches | ASG instance refresh, ECS rolling update | VMSS rolling upgrade, AKS rolling update |
| **Blue/green** | Two full environments, switch traffic | CodeDeploy blue/green (EC2, ECS), ALB listener switch, Route 53 weights | **App Service deployment slots** (swap), Front Door/Traffic Manager weights |
| **Canary** | Small % of traffic to the new version, then increase | Lambda aliases with weighted routing via CodeDeploy, ECS blue/green with canary, API Gateway canary | Container Apps revision traffic splitting, slot traffic %, AKS with Flagger/Argo Rollouts |
| **Feature flags** | Deploy dark, release by flag | AppConfig feature flags | App Configuration feature manager |

- **Database changes** must be backward compatible across versions (expand → migrate → contract) or blue/green breaks.
- **Pipeline stages:** build → unit test → security scans (SAST, dependency, IaC, container image) → package/sign → deploy to dev → integration tests → approval → staged prod rollout with automatic rollback on alarms.
- **Identity:** pipelines use OIDC federation (day 8), never long-lived keys.

## Architect's lens

- Automatic **rollback on alarms** (CodeDeploy alarm rollback, Container Apps revision traffic revert) turns a bad deploy into a non-event.
- Keep environments identical through IaC; differences are parameters.
- Prefer GitHub Actions or Azure DevOps when teams span both clouds; native CodePipeline/CodeBuild is a fine choice for AWS-only shops. (AWS CodeCatalyst no longer accepts new customers.)
- **Exam trap:** "zero-downtime release for an App Service app with instant rollback" → deployment slots with swap.

## Hands-on lab: one workflow, two clouds

Create `.github/workflows/deploy.yml` in a test repo using the OIDC trust from day 8:

```yaml
name: deploy
on: { push: { branches: [main] } }
permissions: { id-token: write, contents: read }
jobs:
  aws:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with: { role-to-assume: "arn:aws:iam::<ACCOUNT_ID>:role/gh-deploy", aws-region: ap-southeast-2 }
      - run: aws s3 sync ./site s3://<BUCKET> --delete
  azure:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: azure/login@v2
        with: { client-id: "<CLIENT_ID>", tenant-id: "<TENANT_ID>", subscription-id: "<SUB_ID>" }
      - run: az storage blob upload-batch -s ./site -d '$web' --account-name <ACCOUNT> --auth-mode login --overwrite
```

1. Push a change and watch both jobs deploy your Project 1 static site.
2. Add an App Service with a `staging` slot, deploy to it, then `az webapp deployment slot swap -g <RG> -n <APP> --slot staging --target-slot production`.
3. Cleanup: remove the slot or the app.

## Check yourself

```quiz
? Which Azure feature provides zero-downtime releases with warm-up and instant rollback for App Service?
* Deployment slots with swap
- Availability sets
- Traffic Manager priority routing
- Azure Backup
> Slots run the new version alongside production; swapping exchanges them after warm-up, and swapping back rolls back.

? You want 10% of Lambda traffic on a new version for 10 minutes, rolling back automatically if errors rise. What do you use?
- Two separate Lambda functions and DNS
* CodeDeploy with a Lambda alias canary deployment and CloudWatch alarm rollback
- Provisioned concurrency
- Step Functions
> CodeDeploy shifts weighted alias traffic and rolls back on alarms.

? Why must database schema changes be backward compatible in blue/green deployments?
- Databases don't support versioning
* Both old and new app versions run against the same database during the switch and after a rollback
- Blue/green needs two databases
- It is required by CodeDeploy
> Expand-migrate-contract keeps both versions working until the old one is retired.
```

## Go deeper

- [CodeDeploy deployment types](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments.html)
- [App Service deployment slots](https://learn.microsoft.com/azure/app-service/deploy-staging-slots)
- [Deployment strategies (AWS whitepaper)](https://docs.aws.amazon.com/whitepapers/latest/overview-deployment-options/deployment-strategies.html)

---
day: 39
title: Governance, compliance and landing zones
summary: Control Tower, AWS Config and SCPs versus Azure Policy, initiatives and Azure landing zones.
time: 2.5 h
aws: [Control Tower, AWS Config, Conformance packs, Organizations, Security Hub]
azure: [Azure Policy, Initiatives, Azure landing zones, Defender for Cloud regulatory compliance, Microsoft Purview]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

Large organisations adopt cloud through a **landing zone**: a pre-built, governed multi-account or multi-subscription environment that new workloads drop into. Designing one is a core senior architect skill and a big part of AZ-305's governance objectives.

## Key concepts

| | AWS | Azure |
|---|---|---|
| Landing zone service / reference | **AWS Control Tower** (account factory, guardrails/controls, log archive and audit accounts), Landing Zone Accelerator | **Azure landing zones** (CAF): accelerators in portal, Bicep (AVM) or Terraform |
| Preventive guardrails | SCPs, RCPs, declarative policies, Control Tower proactive controls (CloudFormation hooks) | Azure Policy **deny**, deny assignments (Deployment Stacks), RBAC |
| Detective guardrails | AWS Config rules, conformance packs, Security Hub standards | Azure Policy **audit**, Defender for Cloud regulatory compliance |
| Auto-remediation | Config remediation (SSM Automation) | Policy **deployIfNotExists / modify** with remediation tasks |
| Inventory / resource graph | AWS Config, Resource Explorer | Azure Resource Graph |
| Data governance | Macie, Lake Formation | Microsoft Purview |

- **Azure Policy effects:** `deny`, `audit`, `append`, `modify`, `deployIfNotExists`, `auditIfNotExists`, `denyAction`, `disabled`. **Initiatives** group policies (for example, the Microsoft cloud security benchmark, ISO 27001, Australian ISM PROTECTED).
- **Design areas (CAF):** billing and tenant, identity, resource organisation, network topology, security, management, governance, platform automation.

## Architect's lens

- **Guardrails, not gates:** preventive controls for the few things that must never happen (public storage, regions outside Australia, disabling logging), detective controls for the rest, with dashboards for owners.
- Build an **account/subscription vending** process so a team gets a compliant environment in hours, not weeks. Otherwise people route around the landing zone.
- For Australian customers, map controls to the **ISM** and **Essential Eight**; for the Philippines, the Data Privacy Act; both clouds publish compliance mappings.
- **Exam trap:** "ensure all new storage accounts have HTTPS only and automatically fix non-compliant ones" → Azure Policy with `modify`/`deployIfNotExists` plus remediation, assigned at management group scope.

## Hands-on lab

1. Azure: assign the built-in "Allowed locations" policy at subscription scope and test it:
   ```bash
   DEF=$(az policy definition list --query "[?displayName=='Allowed locations'].name" -o tsv)
   az policy assignment create --name allowed-au --policy $DEF --scope /subscriptions/<SUB_ID> \
     --params '{"listOfAllowedLocations":{"value":["australiaeast","australiasoutheast"]}}'
   az group create -n rg-day39 -l australiaeast
   az storage account create -g rg-day39 -n stday39$RANDOM -l westus   # should be denied
   az policy state summarize --subscription <SUB_ID> --query "policyAssignments[].{name:policyAssignmentId, nonCompliant:results.nonCompliantResources}"
   ```
2. AWS: enable AWS Config with a managed rule:
   ```bash
   aws configservice put-config-rule --config-rule '{"ConfigRuleName":"s3-public-read-prohibited","Source":{"Owner":"AWS","SourceIdentifier":"S3_BUCKET_PUBLIC_READ_PROHIBITED"}}'
   aws configservice describe-compliance-by-config-rule --config-rule-names s3-public-read-prohibited
   ```
   (Config needs a recorder and delivery channel first; the console's 1-click setup creates them.)
3. Read the Control Tower "landing zone" setup page and the Azure landing zone diagram. List the accounts/subscriptions each creates.
4. Cleanup: delete the policy assignment, `rg-day39`, the Config rule and recorder.

## Check yourself

```quiz
? Which Azure Policy effect deploys a missing diagnostic setting when a resource is created?
- audit
- deny
* deployIfNotExists
- append
> deployIfNotExists runs a template deployment when the related resource is missing; remediation tasks fix existing resources.

? Which AWS service sets up a multi-account landing zone with account factory and guardrails?
* AWS Control Tower
- AWS Config
- AWS Service Catalog
- AWS Systems Manager
> Control Tower orchestrates Organizations, IAM Identity Center, CloudTrail, Config and controls.

? A company wants to detect (not block) S3 buckets without default encryption across all accounts. What fits?
- An SCP
* AWS Config rules or a conformance pack, aggregated across the organization
- A bucket policy
- GuardDuty
> Detective controls report non-compliance; aggregators give a single view across accounts.
```

## Go deeper

- [AWS Control Tower](https://docs.aws.amazon.com/controltower/latest/userguide/what-is-control-tower.html)
- [Azure landing zones](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/)
- [Azure Policy effects](https://learn.microsoft.com/azure/governance/policy/concepts/effect-basics)

---
day: 40
title: Cost management and FinOps
summary: Visibility, allocation and optimisation with Cost Explorer, CUR and Compute Optimizer versus Cost Management, Advisor and reservations.
time: 2 h
aws: [Cost Explorer, Budgets, Cost and Usage Report (CUR 2.0), Compute Optimizer, Cost Optimization Hub]
azure: [Cost Management, Budgets, Advisor, Reservations, Savings plans, Azure Hybrid Benefit]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Cost Optimization is 20% of SAA-C03 and a pillar on both frameworks. In real projects, the architect who can cut a bill by 30% without hurting reliability gets the next project.

## FinOps loop

1. **Inform:** visibility and allocation (tags, accounts/subscriptions, showback/chargeback, cost per customer or per transaction).
2. **Optimise:** right-size, schedule, use commitments, change architecture.
3. **Operate:** budgets, anomaly alerts, ownership, regular reviews.

| | AWS | Azure |
|---|---|---|
| Explore and forecast | Cost Explorer | Cost Management cost analysis |
| Detailed billing export | CUR 2.0 / Data Exports (to S3, query with Athena) | Cost exports (FOCUS format) to Storage |
| Budgets and alerts | AWS Budgets (+ budget actions), Cost Anomaly Detection | Budgets, anomaly alerts, action groups |
| Recommendations | Compute Optimizer, Cost Optimization Hub, Trusted Advisor | Azure Advisor cost recommendations |
| Commitments | Savings Plans, Reserved Instances (EC2, RDS, ElastiCache, OpenSearch, Redshift) | Reservations (VMs, SQL, Cosmos DB...), savings plan for compute |
| Licence savings | BYOL, License Manager | **Azure Hybrid Benefit**, dev/test pricing |

## Top optimisation levers

- **Turn things off:** schedule non-prod (nights and weekends off saves ~65%), delete idle resources, unattached disks, old snapshots, idle load balancers and NAT gateways.
- **Right-size** with Compute Optimizer / Advisor; move to Graviton or Cobalt where possible.
- **Commit** to the steady baseline (Savings Plans / reservations).
- **Storage lifecycle** and intelligent tiering (day 21).
- **Data transfer:** keep traffic in-zone and in-region where safe, use endpoints instead of NAT, CDN for egress-heavy content.
- **Architecture changes:** serverless for spiky workloads, managed services over self-run clusters, caching to shrink databases.

## Architect's lens

- Express cost as a **unit metric** (cost per order, per active user). It turns "the bill went up" into "cost per order fell while orders doubled".
- Every design document should include a cost estimate and the assumptions behind it.
- **Exam trap:** "reduce cost of dev environments used only in business hours" → instance scheduling (Instance Scheduler on AWS, Azure Automation / auto-shutdown), not reservations.

## Hands-on lab

1. AWS: get last month's cost by service and the Savings Plans recommendation:
   ```bash
   aws ce get-cost-and-usage --time-period Start=$(date -d "$(date +%Y-%m-01) -1 month" +%F),End=$(date +%Y-%m-01) \
     --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE
   aws ce get-savings-plans-purchase-recommendation --savings-plans-type COMPUTE_SP --term-in-years ONE_YEAR \
     --payment-option NO_UPFRONT --lookback-period-in-days THIRTY_DAYS
   ```
2. Azure: open **Cost Management → Cost analysis**, group by resource group and by tag, then set up a daily export to a storage account.
3. Take your capstone draft (or the 3-tier app from Project 2) and produce a monthly estimate in both pricing calculators. Find three changes that each cut at least 10%.
4. Cleanup: remove any export you don't want.

## Module review

Write a one-page "operations model" for a workload: what is monitored, who gets alerted, how it's deployed, which guardrails apply, and how cost is reviewed monthly.

## Check yourself

```quiz
? Development VMs are used only 8 a.m.–6 p.m. on weekdays. What saves the most?
- 3-year reservations
* Schedule them to stop outside business hours
- Move them to a bigger size
- Buy Spot capacity for databases
> Running 50 of 168 hours a week cuts compute cost by about 70%; reservations would pay for idle time.

? Which AWS feature lets you analyse detailed line-item billing data with SQL?
- Cost Explorer only
* Cost and Usage Report (CUR 2.0 / Data Exports) delivered to S3 and queried with Athena
- AWS Budgets
- Trusted Advisor
> CUR provides the most granular billing data, which you can query with Athena or load into a warehouse.

? What is a unit cost metric?
* Cloud cost divided by a business driver, such as cost per order
- The price of one VM
- The cheapest SKU in a family
- The monthly budget limit
> Unit metrics show whether efficiency improves as the business grows.
```

## Go deeper

- [AWS Cost Management](https://docs.aws.amazon.com/cost-management/latest/userguide/what-is-costmanagement.html)
- [Azure Cost Management](https://learn.microsoft.com/azure/cost-management-billing/costs/overview-cost-management)
- [FinOps Foundation framework](https://www.finops.org/framework/)
