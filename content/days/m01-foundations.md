---
day: 1
title: The Solution Architect role and your 50-day game plan
summary: What a solution architect actually does, how the AWS and Azure certifications fit together, and how to set up safe study accounts.
time: 2 h
aws: [AWS Organizations, AWS Budgets, IAM Identity Center]
azure: [Azure subscriptions, Cost Management budgets, Microsoft Entra ID]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

A solution architect turns business requirements into a design that is secure, reliable, fast enough and affordable, then explains the trade-offs to people who don't care about the technology. With 19 years of engineering behind you, you already make design decisions every week. The gap is usually breadth (knowing every building block on two clouds) and the habit of justifying choices against non-functional requirements.

## Key concepts

- **Functional vs non-functional requirements (NFRs).** Functional = what the system does. NFRs = how well: availability, latency, throughput, RTO/RPO, security, compliance, cost, operability. Architects live in the NFRs.
- **The architect's loop:** clarify requirements → identify constraints → propose 2–3 options → compare trade-offs → recommend one → document the decision (ADR) → validate with a prototype or proof of concept.
- **Shared responsibility.** The provider secures the cloud (facilities, hardware, hypervisor). You secure what you put in it (identity, data, network rules, OS patching on IaaS). The line moves toward the provider as you go IaaS → PaaS → SaaS.
- **Certification map:**
  - AWS Certified Solutions Architect – Associate (**SAA-C03**): 65 questions, 130 minutes, pass mark 720/1000. Domains: secure (30%), resilient (26%), high-performing (24%), cost-optimized (20%).
  - Microsoft Certified: Azure Solutions Architect Expert = **AZ-305** (design) plus an active **Azure Administrator Associate (AZ-104)**. You can sit them in either order; the badge appears when you hold both.
  - Stretch goal after this plan: AWS Solutions Architect – Professional (**SAP-C02**).

| | AWS | Azure |
|---|---|---|
| Top-level container | AWS Organization (management account) | Microsoft Entra tenant |
| Billing / isolation boundary | Account | Subscription |
| Grouping of resources | Tags, Resource Groups (logical) | Resource group (every resource must be in one) |
| Human sign-in | IAM Identity Center | Microsoft Entra ID |
| Spend guardrail | AWS Budgets + Cost Anomaly Detection | Cost Management budgets + anomaly alerts |

## Architect's lens

> **Study rhythm that works for experienced engineers:** read the concept (30 min) → do the lab (60–90 min) → answer the quiz and write a 5-line "how I'd explain this to a CTO" note (15 min). The note is what makes it stick in interviews.

Plan your exams as checkpoints, not the goal. A realistic path inside these 50 days: book SAA-C03 for around day 36–40 (after the integration module), and AZ-104 + AZ-305 for the weeks after day 50 using the review pages. Booking a date early is the strongest motivator there is.

## Hands-on lab: safe study accounts

1. **AWS:** create a fresh account for study (don't use a work account). Turn on MFA for the root user, then never use root again.
2. Create a budget alert at a small amount (for example USD 10/month):
   ```bash
   aws budgets create-budget --account-id <ACCOUNT_ID> \
     --budget '{"BudgetName":"study-cap","BudgetLimit":{"Amount":"10","Unit":"USD"},"TimeUnit":"MONTHLY","BudgetType":"COST"}' \
     --notifications-with-subscribers '[{"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":80},"Subscribers":[{"SubscriptionType":"EMAIL","Address":"you@example.com"}]}]'
   ```
3. Enable **IAM Identity Center**, create a user for yourself with the `AdministratorAccess` permission set, and sign in through the access portal from now on.
4. **Azure:** create a free account or pay-as-you-go subscription. In **Cost Management → Budgets**, add a monthly budget with an 80% alert.
5. Install the CLIs and sign in:
   ```bash
   aws configure sso          # uses your Identity Center user
   az login
   az account show --output table
   ```
6. Set your default regions close to you: `ap-southeast-2` (Sydney) on AWS and `australiaeast` on Azure.

**Cleanup habit:** end every lab by deleting what you created. Put each lab in its own resource group (Azure) or tag everything `lab=dayNN` (AWS) so cleanup is one command.

## Check yourself

```quiz
? Under the shared responsibility model, who patches the guest operating system on an EC2 instance or Azure VM?
- The cloud provider
* The customer
- Both share it equally
- Nobody, it is patched automatically
> On IaaS the guest OS is yours. Managed services such as RDS or Azure SQL Database move patching to the provider.

? What do you need to hold the Microsoft Certified: Azure Solutions Architect Expert badge?
- AZ-305 only
- AZ-900 and AZ-305
* AZ-305 and an active Azure Administrator Associate (AZ-104)
- AZ-204 and AZ-305
> AZ-305 is the design exam; the expert badge also requires the Azure Administrator Associate certification.

? Which SAA-C03 domain carries the most weight?
* Design Secure Architectures
- Design Resilient Architectures
- Design High-Performing Architectures
- Design Cost-Optimized Architectures
> Security is 30% of SAA-C03. Expect IAM, encryption and network-isolation questions throughout the exam.
```

## Go deeper

- [SAA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/examguides/solutions-architect-associate-03.html)
- [AZ-305 study guide](https://learn.microsoft.com/credentials/certifications/resources/study-guides/az-305)
- [Azure Solutions Architect Expert certification](https://learn.microsoft.com/credentials/certifications/azure-solutions-architect/)
- [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)

---
day: 2
title: Global infrastructure - regions, zones and the edge
summary: How regions, availability zones and edge locations shape latency, resilience and data residency on both clouds.
time: 2 h
aws: [Regions, Availability Zones, Local Zones, CloudFront edge]
azure: [Regions, Availability zones, Region pairs, Front Door edge]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Every design question starts with "where does this run?". Region choice drives latency to users, which services are available, data residency (for example Australian government or health data) and price. Zone choice drives how much of an outage you survive.

## Key concepts

- **Region:** a geographic area with multiple isolated data-centre groups. Pick by user latency, compliance, service availability and cost (prices differ by region).
- **Availability Zone (AZ):** one or more physically separate data centres with independent power, cooling and network, connected to the other zones in the region by low-latency links. Spreading across zones protects against a data-centre failure.
- **Zonal vs zone-redundant resources.** A zonal resource is pinned to one zone (an EC2 instance, an Azure VM in zone 2). A zone-redundant service replicates across zones for you (S3, DynamoDB, zone-redundant Azure SQL, ZRS storage).
- **Edge:** points of presence used by CDNs, DNS and global load balancers (CloudFront, Route 53, Global Accelerator; Azure Front Door, Azure DNS, Traffic Manager).
- **Azure region pairs:** many Azure regions are paired (Australia East ↔ Australia Southeast). Pairs matter for geo-redundant storage replication targets and sequenced platform updates. Newer regions may have no pair, so you choose the secondary yourself.
- **AWS extras:** Local Zones (compute close to a metro), Wavelength (5G edge), Outposts (AWS racks on-premises).

| Concept | AWS | Azure |
|---|---|---|
| Isolated locations in a region | Availability Zones (3+ per region) | Availability zones (3 in supported regions) |
| Single-DC fault isolation for VMs | Placement groups (spread) | Availability sets (fault/update domains) |
| Metro edge compute | Local Zones | Extended Zones |
| On-prem extension | Outposts | Azure Local (formerly Azure Stack HCI) |
| Global anycast entry | Global Accelerator, CloudFront | Front Door, cross-region Load Balancer |

## Architect's lens

- **Latency budget:** same-zone ≈ sub-millisecond, cross-zone ≈ 1–2 ms, Sydney ↔ Singapore ≈ 90 ms, Sydney ↔ US West ≈ 140+ ms. A chatty app that makes 30 sequential calls across regions is a design bug, not a tuning problem.
- **Cross-zone data transfer costs money on AWS** (per GB each way). Keep chatty tiers in the same zone where you can, but never at the price of single-zone deployment for production.
- **Not every service is in every region** and not every Azure region supports zones. Check before you promise a design.
- **Exam trap:** "highly available" almost always means multi-AZ. "Disaster recovery" or "regional outage" means multi-region.

## Hands-on lab

1. List regions and zones on both clouds:
   ```bash
   aws ec2 describe-availability-zones --region ap-southeast-2 \
     --query "AvailabilityZones[].{Name:ZoneName,Id:ZoneId}" --output table
   az account list-locations --query "[?metadata.regionCategory=='Recommended'].{name:name, pair:metadata.pairedRegion[0].name}" -o table
   ```
2. Notice that AWS **zone names** (`ap-southeast-2a`) map to different physical **zone IDs** (`apse2-az1`) per account. Use zone IDs when coordinating across accounts.
3. Check which VM sizes are offered per zone in Azure:
   ```bash
   az vm list-skus --location australiaeast --size Standard_B2s --zone --output table
   ```
4. Measure latency from your laptop to a few regions with a browser-based tool such as the CloudPing sites, and write down which region you'd choose for users in Manila, Sydney and Singapore, and why.

## Check yourself

```quiz
? A workload must survive the loss of a single data centre with no manual action. What is the minimum design?
- One instance with automated backups
* Instances spread across at least two availability zones behind a load balancer
- Two instances in the same availability zone
- A second region with DNS failover
> Multi-AZ protects against a data-centre failure. Multi-region is for regional disasters and costs much more.

? Why should you use AWS zone IDs rather than zone names when two accounts coordinate placement?
- Zone names are deprecated
* Zone names are mapped to different physical zones per account
- Zone IDs are cheaper
- Only zone IDs work with the CLI
> AWS shuffles the name-to-zone mapping per account to spread load. Zone IDs such as apse2-az1 are the same physical zone everywhere.

? What is an Azure region pair mainly used for?
- Doubling the number of availability zones
* Default geo-replication targets and sequenced platform maintenance
- Free cross-region bandwidth
- Running one VM across two regions
> GRS storage replicates to the paired region, and Azure avoids updating both regions of a pair at once.
```

## Go deeper

- [AWS Global Infrastructure](https://aws.amazon.com/about-aws/global-infrastructure/)
- [Azure availability zones overview](https://learn.microsoft.com/azure/reliability/availability-zones-overview)
- [Azure region pairs and nonpaired regions](https://learn.microsoft.com/azure/reliability/regions-paired)

---
day: 3
title: Resource hierarchy, accounts, subscriptions and tags
summary: How AWS Organizations and Azure management groups structure accounts and subscriptions, and how tags make cost and ownership visible.
time: 2.5 h
aws: [AWS Organizations, OUs, SCPs, Tag policies]
azure: [Management groups, Subscriptions, Resource groups, Azure Policy]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

The way you carve up accounts or subscriptions is the first big decision in any enterprise cloud. It sets your blast radius, billing visibility, who can do what, and where guardrails apply. Getting it wrong is expensive to undo.

## Key concepts

- **AWS:** an **Organization** has one management account and member accounts grouped into **Organizational Units (OUs)**. **Service Control Policies (SCPs)** set the maximum permissions for every principal in an account (they never grant, only limit). **Resource Control Policies (RCPs)** limit what can be done to resources, such as blocking access from outside your org.
- **Azure:** tenant → **management groups** (up to six levels below the root) → **subscriptions** → **resource groups** → resources. **Azure Policy** and **RBAC** assignments inherit down the tree.
- **Account/subscription vending:** enterprises create one account or subscription per workload per environment (prod, non-prod, sandbox). It gives clean billing, small blast radius and simple permissions.
- **Tags:** key/value metadata for cost allocation, ownership and automation. Enforce them: AWS tag policies + SCPs; Azure Policy with `require`/`inherit tag` effects.

| | AWS | Azure |
|---|---|---|
| Grouping of accounts/subscriptions | Organizational Units | Management groups |
| Permission ceiling | SCPs (and RCPs) | Azure Policy deny + RBAC (no direct equivalent of SCP; Policy controls *what* can be deployed) |
| Mandatory resource container | None (accounts) | Resource group |
| Landing zone service | AWS Control Tower | Azure landing zone accelerators (CAF) |
| Cost split | Cost allocation tags, linked accounts | Tags, subscriptions, cost allocation rules |

## Architect's lens

- **A typical AWS OU layout:** Security (log archive, audit), Infrastructure (networking, shared services), Workloads (Prod, Non-Prod), Sandbox, Suspended. Keep the management account empty of workloads.
- **A typical Azure layout (CAF):** Root → Platform (Identity, Management, Connectivity) and Landing Zones (Corp, Online) → Sandbox, Decommissioned.
- **Resource groups should share a lifecycle.** If you'd delete them together, they belong together.
- **Exam trap:** SCPs don't affect the management account, and they don't grant permissions. A user needs an IAM allow *and* no SCP deny.

## Hands-on lab

1. AWS: create an OU and a deny-region SCP (if you have Organizations enabled):
   ```bash
   aws organizations create-organizational-unit --parent-id <ROOT_ID> --name Sandbox
   cat > deny-regions.json <<'EOF'
   {"Version":"2012-10-17","Statement":[{"Sid":"DenyOutsideAU","Effect":"Deny",
     "NotAction":["iam:*","organizations:*","sts:*","support:*","budgets:*","cloudfront:*","route53:*"],
     "Resource":"*","Condition":{"StringNotEquals":{"aws:RequestedRegion":["ap-southeast-2","ap-southeast-4"]}}}]}
   EOF
   aws organizations create-policy --name deny-non-au --type SERVICE_CONTROL_POLICY \
     --content file://deny-regions.json --description "Keep workloads in Australia"
   ```
2. Azure: create a management group, a resource group with tags, and assign the built-in "Require a tag on resource groups" policy:
   ```bash
   az account management-group create --name mg-sandbox
   az group create -n rg-day03 -l australiaeast --tags owner=me env=lab
   az policy definition list --query "[?displayName=='Require a tag on resource groups'].name" -o tsv
   az policy assignment create --name require-owner --scope /subscriptions/<SUB_ID> \
     --policy <DEFINITION_NAME_FROM_ABOVE> --params '{"tagName":{"value":"owner"}}'
   ```
3. Try `az group create -n rg-untagged -l australiaeast` and watch it fail.
4. Cleanup: delete the policy assignment and `rg-day03`.

## Check yourself

```quiz
? An SCP allows only ec2:* actions. A user's IAM policy allows s3:*. What can the user do?
- Both EC2 and S3 actions
- Only S3 actions
* Neither, because the effective permission is the intersection
- Only EC2 actions
> The effective permission is what both allow. The SCP allows EC2 and the IAM policy allows S3, so nothing overlaps.

? Which Azure scope sits directly above subscriptions?
- Resource group
* Management group
- Tenant root only
- Region
> Management groups organise subscriptions; policies and role assignments there inherit down.

? Why do enterprises create a separate account or subscription per workload and environment?
- Cloud providers require it
* Smaller blast radius, clear billing and simpler permissions
- It is the only way to use tags
- It makes networking cheaper
> Isolation by account or subscription is the strongest boundary you can get, and it maps cost to owners.
```

## Go deeper

- [AWS Organizations SCPs](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)
- [Azure management groups](https://learn.microsoft.com/azure/governance/management-groups/overview)
- [Azure landing zone resource organization](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/design-area/resource-org)

---
day: 4
title: Well-Architected frameworks and trade-offs
summary: The AWS six pillars and Azure five pillars, and how to use them to argue for one design over another.
time: 2 h
aws: [AWS Well-Architected Tool]
azure: [Azure Well-Architected Framework, Azure Advisor]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Both exams are written around their provider's Well-Architected Framework, and so are real design reviews. The pillars give you a shared vocabulary for trade-offs: "this option improves reliability but raises cost by 40%".

## Key concepts

| AWS (6 pillars) | Azure (5 pillars) | The question it asks |
|---|---|---|
| Operational Excellence | Operational Excellence | Can we run, observe and change it safely? |
| Security | Security | Are identity, data and network protected? |
| Reliability | Reliability | Does it recover from failure and meet its targets? |
| Performance Efficiency | Performance Efficiency | Does it scale and use resources well? |
| Cost Optimization | Cost Optimization | Are we paying only for value? |
| Sustainability | (covered across pillars) | Are we minimising environmental impact? |

- **Design principles worth memorising:** automate everything, assume failure, scale horizontally, use managed services, make small reversible changes, apply security at every layer, measure before optimising.
- **Lenses** add industry or workload depth (Serverless Lens, SaaS Lens, Azure workload guides for AI, SAP, AVD and more).
- **Tools:** the AWS Well-Architected Tool runs questionnaires against a workload and tracks risks; Azure has the Well-Architected Review assessment and **Azure Advisor** scores.

## Architect's lens

Trade-offs are the job. Common tensions:

- **Reliability vs cost:** multi-region active/active doubles infrastructure. Ask what an hour of downtime costs the business first.
- **Security vs operability:** private endpoints everywhere improve security but complicate DNS and troubleshooting.
- **Performance vs cost:** provisioned capacity is predictable; on-demand or serverless is cheaper at low or spiky load.
- **Speed vs governance:** strict guardrails slow teams down unless you provide paved roads (templates, golden pipelines).

Use this sentence pattern in exams and interviews: *"Given requirement X, I'd choose A over B because it meets the RTO at lower cost; the trade-off is Y, which we mitigate with Z."*

## Hands-on lab

1. In the AWS console, open **Well-Architected Tool → Define workload**. Describe an app you know from work (any app), answer the Reliability pillar questions honestly, and note the high-risk items.
2. In Azure, open **Advisor**, look at the score and recommendations for your subscription (it will be sparse in a new subscription, which is fine), then open the [Well-Architected Review](https://learn.microsoft.com/assessments/azure-architecture-review/) and run the Reliability section.
3. Write a one-page "risk register" with the top 5 risks and a mitigation for each. This becomes a template you will reuse in the capstone.

## Check yourself

```quiz
? Which pillar exists in the AWS framework but not as a separate pillar in Azure's?
- Reliability
- Operational Excellence
* Sustainability
- Performance Efficiency
> AWS added Sustainability as a sixth pillar. Azure has five pillars and treats sustainability as guidance across them.

? A startup has spiky, unpredictable traffic and a small budget. Which design principle fits best?
- Buy three-year reserved capacity for peak load
* Use managed, scale-to-demand services and pay per use
- Run active/active in three regions
- Overprovision to avoid throttling
> Pay-per-use and automatic scaling match spiky demand and keep idle cost near zero.

? What is the best way to justify a design choice to stakeholders?
- Say it is the newest service
* Tie it to a requirement and state the trade-off and mitigation
- Point out that the exam recommends it
- Show the pricing page
> Decisions must trace back to requirements. Naming the trade-off builds trust.
```

## Go deeper

- [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html)
- [Azure Well-Architected Framework](https://learn.microsoft.com/azure/well-architected/)
- [Azure Architecture Center](https://learn.microsoft.com/azure/architecture/)

---
day: 5
title: Tooling - CLI, CloudShell and your first Infrastructure as Code
summary: Deploy the same small stack with CloudFormation and Bicep, and see why architects insist on Infrastructure as Code.
time: 2.5 h
aws: [AWS CLI, CloudShell, CloudFormation, CDK]
azure: [Azure CLI, Cloud Shell, Bicep, ARM]
project: p1
exams: [SAA-C03, AZ-104]
---

## Why it matters

Click-ops doesn't scale, can't be reviewed and can't be rebuilt in another region at 2 a.m. Every architecture you design should be deployable from code. Both exams expect you to know the native IaC tool; real teams often use Terraform across both clouds.

## Key concepts

| | AWS | Azure | Cross-cloud |
|---|---|---|---|
| Native declarative IaC | CloudFormation (YAML/JSON) | ARM templates / **Bicep** | Terraform / OpenTofu, Pulumi |
| Code-first IaC | AWS CDK (TypeScript, Python, …) | Bicep modules, Azure Developer CLI (`azd`) | Pulumi, CDK for Terraform |
| Deployment unit | Stack (and StackSets across accounts/regions) | Deployment at resource group/subscription/MG scope; **Deployment Stacks** | Workspace/state |
| Preview changes | Change sets | `what-if` | `plan` |
| Drift detection | Drift detection on stacks | Deployment Stacks + Policy | `plan` shows drift |

- **Idempotent and declarative:** you describe the end state; the engine works out create/update/delete.
- **State:** CloudFormation and ARM keep state in the service; Terraform keeps a state file (store it remotely with locking: S3 + DynamoDB/S3 lock file, or Azure Storage blob lease).
- **Azure Blueprints is being retired** (phased from July 2026, fully by January 2027). Use **Template Specs** for versioned templates and **Deployment Stacks** for lifecycle and deny settings.

## Hands-on lab: same bucket, two clouds

1. AWS – save as `bucket.yaml` and deploy:
   ```yaml
   AWSTemplateFormatVersion: "2010-09-09"
   Parameters:
     Env: { Type: String, Default: lab }
   Resources:
     LabBucket:
       Type: AWS::S3::Bucket
       Properties:
         BucketEncryption:
           ServerSideEncryptionConfiguration:
             - ServerSideEncryptionByDefault: { SSEAlgorithm: AES256 }
         PublicAccessBlockConfiguration:
           BlockPublicAcls: true
           BlockPublicPolicy: true
           IgnorePublicAcls: true
           RestrictPublicBuckets: true
         Tags: [{ Key: env, Value: !Ref Env }]
   Outputs:
     BucketName: { Value: !Ref LabBucket }
   ```
   ```bash
   aws cloudformation deploy --stack-name day05 --template-file bucket.yaml
   aws cloudformation describe-stacks --stack-name day05 --query "Stacks[0].Outputs"
   ```
2. Azure – save as `storage.bicep` and deploy:
   ```bicep
   param location string = resourceGroup().location
   param env string = 'lab'
   resource sa 'Microsoft.Storage/storageAccounts@2023-05-01' = {
     name: 'st${uniqueString(resourceGroup().id)}'
     location: location
     sku: { name: 'Standard_ZRS' }
     kind: 'StorageV2'
     tags: { env: env }
     properties: {
       minimumTlsVersion: 'TLS1_2'
       allowBlobPublicAccess: false
       supportsHttpsTrafficOnly: true
     }
   }
   output storageName string = sa.name
   ```
   ```bash
   az group create -n rg-day05 -l australiaeast
   az deployment group what-if -g rg-day05 -f storage.bicep
   az deployment group create -g rg-day05 -f storage.bicep
   ```
3. Change the tag value in both templates, preview (`aws cloudformation deploy` creates a change set; `what-if` for Bicep) and redeploy. Notice no resource is recreated.
4. Cleanup: `aws cloudformation delete-stack --stack-name day05` (empty the bucket first if you uploaded files) and `az group delete -n rg-day05 --yes`.

**Project:** start [Project 1 – Static site on both clouds](../projects/p1.html) this weekend.

## Check yourself

```quiz
? What shows you the changes a Bicep deployment will make before you apply it?
- az deployment group validate
* az deployment group what-if
- az bicep build
- az resource list
> what-if compares the template to the current state and lists creates, modifies and deletes. Validate only checks syntax and API rules.

? Where should a team keep Terraform state for a shared environment?
- On each engineer's laptop
- In the Git repository
* In remote storage with locking, such as S3 or an Azure Storage blob
- In a CloudFormation stack
> Remote state with locking stops two people applying at once and keeps secrets out of Git.

? Azure Blueprints is being retired. What replaces it?
- ARM templates only
* Template Specs and Deployment Stacks
- Azure Arc
- Management groups
> Template Specs store versioned templates; Deployment Stacks handle assignment, lifecycle and deny settings.
```

## Go deeper

- [CloudFormation user guide](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/Welcome.html)
- [Bicep documentation](https://learn.microsoft.com/azure/azure-resource-manager/bicep/overview)
- [Deployment Stacks](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deployment-stacks)
