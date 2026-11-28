---
day: 41
title: Designing for high availability
summary: Availability math, composite SLAs, static stability and multi-AZ and multi-region patterns.
time: 2.5 h
aws: [Multi-AZ services, Route 53 ARC, Elastic Load Balancing]
azure: [Availability zones, Zone-redundant services, Azure reliability guides]
exams: [SAA-C03, AZ-305]
---

## Why it matters

"Design for 99.95%" is meaningless unless you can do the arithmetic and know which components limit you. AZ-305 asks you to recommend HA for compute, relational and non-relational data; SAA-C03 devotes 26% to resilience.

## Key concepts

- **Availability → downtime per month (30 days):** 99% ≈ 7.2 h · 99.9% ≈ 43 min · 99.95% ≈ 22 min · 99.99% ≈ 4.3 min · 99.999% ≈ 26 s.
- **Composite SLA (serial dependencies):** multiply. Web app 99.95% × database 99.99% ≈ 99.94%. Every hard dependency lowers the ceiling.
- **Redundancy (parallel):** 1 − (1 − A)ⁿ. Two independent 99.9% regions ≈ 99.9999% *if* failover is automatic and failures really are independent (they rarely are perfectly).
- **Static stability:** the system keeps working during a failure **without needing to make changes** (for example, run enough capacity in each AZ to absorb losing one, instead of relying on scaling during the event).
- **Cell-based architecture / shuffle sharding:** split customers into independent cells so one failure affects a fraction of them.
- **Health checks and graceful degradation:** shallow (process up) vs deep (dependencies OK) checks; serve cached or read-only content when a dependency fails.

## Patterns

| Pattern | Typical target | Notes |
|---|---|---|
| Single AZ/zone | ~99.5–99.9% | Dev/test only |
| Multi-AZ active/active (stateless tier) + Multi-AZ database | 99.95–99.99% | Default for production |
| Multi-region active/passive | Survives regional outage; RTO minutes–hours | Data replication lag defines RPO |
| Multi-region active/active | Highest; RTO ~0 | Needs conflict handling, global data stores (DynamoDB global tables, Cosmos DB multi-write, Aurora Global DB with write forwarding) and global routing |

## Architect's lens

- Ask for the **business** requirement: what does an hour of downtime cost? Then price each option. Don't over-engineer a back-office app to 99.99%.
- Remove **single points of failure** you control: one NAT gateway, one VPN tunnel, a single-instance cache, one person with the admin password.
- Control planes are less available than data planes; design failover so it doesn't depend on calling a control plane API during the outage (Route 53 ARC routing controls, pre-provisioned capacity).
- **Exam trap:** "minimise impact of an AZ failure on an Auto Scaling group with 6 instances" → spread across 3 AZs (2 per AZ), sized so 4 instances still carry the load.

## Hands-on lab: availability math drill

1. Calculate the composite availability of: Front Door (99.99%) → App Service (99.95%) → Azure SQL zone-redundant Business Critical (99.995%) → Key Vault (99.99%). What is the monthly downtime budget?
2. Same for CloudFront (99.9%) → ALB (99.99%) → ECS on Fargate (99.99%) → Aurora (99.99%).
3. Redesign one of them to reach 99.99% overall. What must change, and what does it cost?
4. In the Azure portal, open **Resiliency** (or the reliability guides) for one service you use and check whether your region supports zone redundancy for it.

## Check yourself

```quiz
? A web tier with 99.95% availability depends on a database with 99.99%. What is the approximate composite availability?
- 99.99%
- 99.97%
* 99.94%
- 99.995%
> Serial dependencies multiply: 0.9995 × 0.9999 ≈ 0.9994.

? What does static stability mean?
* The system keeps operating through a failure without needing to change or scale anything
- The system never changes configuration
- The system has no dynamic scaling
- The system uses only static websites
> Pre-provisioned capacity in each zone means losing one zone needs no reaction from control planes.

? How much downtime per month does 99.9% allow?
- About 4 minutes
* About 43 minutes
- About 7 hours
- About 26 seconds
> 0.1% of 30 days × 24 h × 60 min ≈ 43 minutes.
```

## Go deeper

- [AWS Reliability pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html)
- [Azure reliability documentation](https://learn.microsoft.com/azure/reliability/overview)
- [Static stability using AZs (Amazon Builders' Library)](https://aws.amazon.com/builders-library/static-stability-using-availability-zones/)

---
day: 42
title: Disaster recovery strategies
summary: Backup and restore, pilot light, warm standby and multi-site, with AWS Backup, Elastic Disaster Recovery, Azure Backup and Site Recovery.
time: 2.5 h
aws: [AWS Backup, Elastic Disaster Recovery, Aurora Global Database, Route 53 ARC]
azure: [Azure Backup, Azure Site Recovery, Backup vaults, Geo-replication]
project: p7
exams: [SAA-C03, AZ-305]
---

## Why it matters

Disaster recovery is a business decision expressed in two numbers, RTO and RPO. Both exams test the four DR strategies, and in practice DR is where unrealistic promises are most common.

## The four strategies

| Strategy | RPO / RTO | What runs in the DR region | Relative cost |
|---|---|---|---|
| **Backup and restore** | Hours / hours–days | Nothing; backups copied cross-region | $ |
| **Pilot light** | Minutes / tens of minutes–hours | Core data replicated live (databases); compute defined in IaC but off | $$ |
| **Warm standby** | Seconds–minutes / minutes | A scaled-down but working copy of the whole stack | $$$ |
| **Multi-site active/active** | ~0 / ~0 | Full production in both regions serving traffic | $$$$ |

| Tooling | AWS | Azure |
|---|---|---|
| Policy-based backup, cross-region and cross-account copies, immutability | AWS Backup (vault lock, logically air-gapped vaults) | Azure Backup (Recovery Services / Backup vaults, immutable vaults, soft delete, multi-user authorization) |
| Continuous VM/server replication and orchestrated failover | **AWS Elastic Disaster Recovery (DRS)** | **Azure Site Recovery (ASR)** with recovery plans |
| Database DR | Aurora Global Database, RDS cross-region replicas, DynamoDB global tables | Failover groups, geo-replication, Cosmos DB multi-region |
| Traffic failover | Route 53 failover/ARC routing controls, Global Accelerator | Front Door, Traffic Manager |

## Architect's lens

- **Ransomware changes DR:** you need backups attackers can't delete (vault lock / immutable vaults, separate accounts or tenants, MFA on deletion) and a clean-room recovery plan.
- **Test it.** Schedule game days; ASR supports test failovers into isolated networks without affecting production; DRS supports drills.
- DR region choice for Australia: Sydney ↔ Melbourne on AWS (`ap-southeast-2` ↔ `ap-southeast-4`), Australia East ↔ Australia Southeast on Azure keep data onshore.
- **Exam trap:** "lowest cost DR with RTO of 24 hours" → backup and restore. "RTO of minutes with a scaled-down copy running" → warm standby.

## Hands-on lab

1. AWS Backup plan with a cross-region copy:
   ```bash
   aws backup create-backup-vault --backup-vault-name vault-syd
   aws backup create-backup-vault --backup-vault-name vault-mel --region ap-southeast-4
   cat > plan.json <<'EOF'
   {"BackupPlanName":"daily-with-dr","Rules":[{"RuleName":"daily","TargetBackupVaultName":"vault-syd",
     "ScheduleExpression":"cron(0 15 * * ? *)","Lifecycle":{"DeleteAfterDays":35},
     "CopyActions":[{"DestinationBackupVaultArn":"arn:aws:backup:ap-southeast-4:<ACCOUNT_ID>:backup-vault:vault-mel","Lifecycle":{"DeleteAfterDays":35}}]}]}
   EOF
   aws backup create-backup-plan --backup-plan file://plan.json
   ```
   Assign resources by tag (`backup=daily`) with `aws backup create-backup-selection`.
2. Azure: enable backup for a VM into a Recovery Services vault:
   ```bash
   az group create -n rg-day42 -l australiaeast
   az backup vault create -g rg-day42 -n rsv-day42 -l australiaeast
   az vm create -g rg-day42 -n vm-day42 --image Ubuntu2404 --size Standard_B1s --admin-username azureuser --generate-ssh-keys --public-ip-address ""
   az backup protection enable-for-vm -g rg-day42 --vault-name rsv-day42 --vm vm-day42 --policy-name DefaultPolicy
   az backup protection backup-now -g rg-day42 --vault-name rsv-day42 --container-name vm-day42 --item-name vm-day42 --backup-management-type AzureIaasVM
   ```
3. Write a one-page DR runbook for Project 2's three-tier app: trigger criteria, who decides, steps, DNS change, validation, fail-back.
4. Cleanup: stop protection and delete backup data (`az backup protection disable ... --delete-backup-data true`), delete the vaults and resource group, delete the AWS backup plan and vaults.

**Project:** [Project 7 – Multi-region DR drill](../projects/p7.html).

## Check yourself

```quiz
? Which DR strategy keeps databases replicated in the DR region but leaves application servers off until a disaster?
- Backup and restore
* Pilot light
- Warm standby
- Multi-site active/active
> Pilot light keeps the critical core (data) live and starts the rest when needed.

? A company needs to replicate on-premises VMware servers to Azure and fail over with an orchestrated plan. Which service?
- Azure Backup
* Azure Site Recovery
- Azure Migrate only
- Azure Arc
> ASR replicates machines continuously and runs recovery plans with test failover.

? Backups must be protected from deletion by a compromised administrator account. What do you use?
- Larger retention periods
* Immutable/locked vaults (AWS Backup Vault Lock, Azure immutable vaults) with separate accounts and MFA-protected operations
- Daily snapshots in the same account
- Encryption at rest only
> Immutability plus separation of duties keeps backups safe from attackers who gain admin rights.
```

## Go deeper

- [Disaster recovery options in the cloud (AWS)](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html)
- [Azure Site Recovery](https://learn.microsoft.com/azure/site-recovery/site-recovery-overview)
- [AWS Elastic Disaster Recovery](https://docs.aws.amazon.com/drs/latest/userguide/what-is-drs.html)

---
day: 43
title: Migration strategy and tooling
summary: The 7 Rs, discovery and assessment, wave planning, and Application Migration Service and DMS versus Azure Migrate.
time: 2.5 h
aws: [Application Migration Service (MGN), DMS, Migration Evaluator, AWS Transform]
azure: [Azure Migrate, Azure Database Migration Service, Cloud Adoption Framework]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Most architect roles in Australia and the Philippines involve migrations: data centre exits, VMware renewals, legacy modernisation. AZ-305 has a whole objective on designing migrations using the Cloud Adoption Framework.

## The 7 Rs

| R | Meaning | Example |
|---|---|---|
| **Retire** | Switch it off | Duplicate reporting server |
| **Retain** | Keep on-prem for now | Mainframe with a 3-year contract |
| **Rehost** | Lift and shift VMs | MGN / Azure Migrate server migration |
| **Relocate** | Move the hypervisor platform | VMware Cloud on AWS / Azure VMware Solution |
| **Replatform** | Lift, tinker and shift | SQL Server VM → RDS / SQL Managed Instance |
| **Repurchase** | Move to SaaS | CRM → Salesforce / Dynamics 365 |
| **Refactor** | Re-architect for cloud-native | Monolith → containers + managed services |

## Phases

1. **Assess:** discovery (servers, dependencies, utilisation), business case (TCO), readiness. AWS: Migration Evaluator, AWS Transform for assessment and VMware/.NET/mainframe modernisation (AWS Migration Hub and Application Discovery Service no longer accept new customers). Azure: **Azure Migrate** (appliance-based discovery, dependency analysis, assessments, business case).
2. **Mobilise / plan:** landing zone ready (Module 8), wave plan grouped by dependencies, pilot migration.
3. **Migrate and modernise:** MGN (block-level replication, test and cut-over instances) / Azure Migrate server migration; DMS / Azure DMS for databases; DataSync / Storage Mover for files.
4. **Operate and optimise:** right-size after 2–4 weeks of real data, commitments, decommission the source.

- **Cloud Adoption Framework (Azure)** phases: Strategy, Plan, Ready, Adopt (migrate/innovate), Govern, Secure, Manage. AWS equivalents: AWS CAF perspectives and the Migration Acceleration Program methodology.

## Architect's lens

- Dependencies decide waves. Moving an app without its database creates cross-site latency; dependency mapping (Azure Migrate, network flow analysis) prevents surprises.
- Rehost first to hit a deadline, then modernise the top 20% of apps that give 80% of the value.
- Plan the **cut-over**: freeze window, final sync, DNS TTL lowered days ahead, rollback criteria and a tested rollback.
- **Exam trap:** "migrate hundreds of VMs quickly with minimal changes and minimal downtime" → Application Migration Service / Azure Migrate (rehost with continuous replication).

## Hands-on lab: migration plan exercise

Scenario: *Mabuhay Retail* runs 120 VMs in a Manila data centre: 60 Windows (IIS, .NET Framework), 40 Linux (Java, Nginx), 15 SQL Server, 5 Oracle. Contract ends in 9 months. Customers are in the Philippines and Australia.

1. Classify the workloads into the 7 Rs with a sentence of justification for each group.
2. Choose a target region on each cloud (consider latency to Manila and Sydney, data residency and service availability).
3. Draft three migration waves and the first pilot app.
4. List the tools you'd use on AWS and on Azure for each step.
5. Write the risks (licensing, skills, data transfer time, Oracle) and mitigations.

Keep this; it's an excellent interview story.

## Check yourself

```quiz
? Moving SQL Server from a VM to Azure SQL Managed Instance with minimal code changes is which R?
- Rehost
* Replatform
- Refactor
- Repurchase
> You change the platform to a managed service but keep the application largely the same.

? Which Azure service discovers on-prem servers, maps dependencies and produces migration assessments?
* Azure Migrate
- Azure Site Recovery only
- Azure Arc
- Azure Advisor
> Azure Migrate provides discovery, assessment, business case and migration tooling.

? What should drive how you group servers into migration waves?
- Alphabetical order of server names
* Application dependencies and business priorities
- Operating system version only
- Server age
> Moving dependent components together avoids latency and broken integrations during the migration.
```

## Go deeper

- [AWS Application Migration Service](https://docs.aws.amazon.com/mgn/latest/ug/what-is-application-migration-service.html)
- [Azure Migrate overview](https://learn.microsoft.com/azure/migrate/migrate-services-overview)
- [Cloud Adoption Framework](https://learn.microsoft.com/azure/cloud-adoption-framework/)

---
day: 44
title: Hybrid and multi-cloud architecture
summary: Azure Arc, Azure Local and AWS Outposts, connecting AWS to Azure, and when multi-cloud is (and isn't) worth it.
time: 2 h
aws: [Outposts, ECS Anywhere, EKS Anywhere, Systems Manager hybrid nodes, Site-to-Site VPN]
azure: [Azure Arc, Azure Local, VPN Gateway, Azure Monitor for hybrid]
exams: [AZ-305]
---

## Why it matters

You're preparing for both clouds, so expect interview questions like "how would you connect AWS and Azure?" and "should we go multi-cloud?". A balanced answer shows senior judgement.

## Key concepts

- **Hybrid management:** **Azure Arc** projects servers, Kubernetes clusters and data services running anywhere (on-prem, AWS, GCP) into Azure Resource Manager, so you can apply Azure Policy, Defender for Cloud, Azure Monitor and RBAC to them. AWS **Systems Manager** hybrid activations do patching/inventory/run-command for on-prem and other-cloud servers.
- **Cloud on-premises:** AWS **Outposts** (racks and servers running AWS services on-site), **Azure Local** (formerly Azure Stack HCI) for running Azure-managed infrastructure on your hardware, Arc-enabled Kubernetes and data services.
- **Containers anywhere:** ECS Anywhere, EKS Anywhere / EKS hybrid nodes, Arc-enabled Kubernetes.
- **Connecting AWS and Azure:** Site-to-Site VPN between an AWS Transit Gateway or virtual private gateway and an Azure VPN Gateway (BGP, redundant tunnels), or a private interconnect through a colocation provider (Direct Connect + ExpressRoute meeting at an exchange such as Equinix/Megaport). Plan non-overlapping CIDRs and DNS forwarding both ways.
- **Identity across clouds:** Entra ID as the IdP for AWS IAM Identity Center (SAML + SCIM provisioning) is a very common enterprise pattern.

## When multi-cloud makes sense

| Good reasons | Weak reasons |
|---|---|
| Acquired company runs on the other cloud | "Avoid lock-in" with no exit plan or budget |
| Best-of-breed service (for example a specific AI model or analytics platform) | Lowest-common-denominator design that uses neither cloud well |
| Regulatory or customer requirement | Assuming it improves availability automatically |
| Negotiating leverage at enterprise scale | Doubling skills, tooling and security effort for a small team |

## Architect's lens

- Prefer **"right cloud for each workload"** with shared identity, networking, observability and policy over running every app on both clouds.
- Portability costs: Kubernetes, Terraform, OpenTelemetry and Postgres help, but data gravity and egress costs remain.
- **Exam trap (AZ-305):** "apply Azure Policy and Defender to servers running in AWS and on-prem" → Azure Arc-enabled servers.

## Hands-on lab

1. Connect a Linux VM running in AWS (or your Lightsail server, if you're comfortable) to **Azure Arc**: portal → Azure Arc → Machines → Add → generate script; run it on the server. Then assign a policy (for example "Configure Linux machines to run Azure Monitor Agent") and watch compliance.
2. Draw the AWS ↔ Azure VPN design: TGW attachment, two tunnels per connection, Azure active-active VPN Gateway, BGP ASNs, CIDRs, DNS resolver endpoints each side.
3. Federate IAM Identity Center with Entra ID (read through the official tutorial; do it if you have both admin rights).
4. Cleanup: disconnect the server from Arc (`azcmagent disconnect`) and delete the Arc resource.

## Check yourself

```quiz
? A company wants to manage on-prem and AWS-hosted Linux servers with Azure Policy and Defender for Cloud. What do they deploy?
* The Azure Connected Machine agent (Azure Arc-enabled servers)
- Azure Site Recovery
- Azure Migrate appliance
- Azure Bastion
> Arc projects external servers into Azure so Azure management services can govern them.

? What's the usual way to give workforce users single sign-on to many AWS accounts using Microsoft Entra ID?
- Create IAM users that match Entra users
* Federate IAM Identity Center with Entra ID using SAML and SCIM provisioning
- Use AWS Directory Service Simple AD
- Share the root credentials through Key Vault
> Entra ID acts as the identity provider; Identity Center maps groups to permission sets across accounts.

? Which is the weakest argument for multi-cloud?
- A newly acquired subsidiary runs on the other cloud
- Regulatory requirements
* Assuming running on two clouds automatically improves availability with no extra design
- Using a best-of-breed service only one cloud offers
> Multi-cloud only improves availability with deliberate, tested design, and it adds cost and complexity.
```

## Go deeper

- [Azure Arc overview](https://learn.microsoft.com/azure/azure-arc/overview)
- [AWS Outposts](https://docs.aws.amazon.com/outposts/latest/userguide/what-is-outposts.html)
- [Multicloud identity: Entra ID with IAM Identity Center](https://learn.microsoft.com/entra/identity/saas-apps/aws-single-sign-on-provisioning-tutorial)

---
day: 45
title: Chaos engineering and resilience testing
summary: AWS Fault Injection Service and Resilience Hub versus Azure Chaos Studio, game days, and the module review.
time: 2 h
aws: [Fault Injection Service, Resilience Hub, Route 53 ARC]
azure: [Chaos Studio, Azure Load Testing]
exams: [SAA-C03, AZ-305]
---

## Why it matters

You don't know your system is resilient until you've broken it on purpose. Mature organisations run controlled experiments to prove their HA and DR designs actually work.

## Key concepts

- **Chaos engineering loop:** define steady state (SLO metrics) → hypothesise ("if one AZ's instances die, p99 latency stays under 500 ms") → inject a fault with a limited blast radius and stop conditions → observe → fix → repeat.
- **AWS Fault Injection Service (FIS):** experiment templates with actions (stop/terminate instances, throttle APIs, inject CPU/memory stress via SSM, network disruption, AZ power interruption scenarios), targets, and **stop conditions** tied to CloudWatch alarms.
- **Azure Chaos Studio:** service-direct faults (shut down VMs, fail over Cosmos DB, AKS chaos via Chaos Mesh) and agent-based faults (CPU, memory, network latency inside VMs), with experiments and selectors.
- **AWS Resilience Hub:** assesses an app against RTO/RPO targets and recommends improvements.
- **Load testing:** Azure Load Testing (JMeter/Locust), Distributed Load Testing on AWS solution; test before peak events.

## Architect's lens

- Start in non-production, small blast radius, with automatic stop conditions; graduate to production game days once observability is solid.
- Test the **people and runbooks** too: who notices, who decides, how long does failover really take?
- Results feed the risk register you started on day 4.

## Hands-on lab

1. AWS FIS: create an experiment template that stops 50% of instances tagged `lab=day17` in your ASG for 5 minutes, with a stop condition on an ALB 5xx alarm. Run it and watch the ASG replace instances. (Console: FIS → Experiment templates → Create.)
2. Azure Chaos Studio: onboard your day-17 scale set as a target (Chaos Studio → Targets → enable service-direct), create an experiment with the "VMSS Shutdown" fault for 5 minutes, grant the experiment identity the required role, and run it.
3. Write the outcome as a short experiment report: hypothesis, method, observations, actions.
4. Cleanup: delete experiments and templates and any remaining lab resources.

## Module review

You should now be able to explain: composite SLAs, the four DR strategies with tooling on both clouds, the 7 Rs, Arc vs Outposts, and how to prove resilience with chaos experiments.

## Check yourself

```quiz
? What protects production during an AWS FIS experiment if things go wrong?
- Running it only at night
* Stop conditions linked to CloudWatch alarms that halt the experiment automatically
- Disabling monitoring
- Using Spot instances
> Stop conditions end an experiment when guardrail metrics breach thresholds.

? Which Azure service runs controlled fault-injection experiments against VMs, AKS and Cosmos DB?
- Azure Load Testing
* Azure Chaos Studio
- Azure Site Recovery
- Azure Advisor
> Chaos Studio provides service-direct and agent-based faults with experiments and permissions.

? What is the first step of a chaos experiment?
* Define the steady state and a hypothesis about it
- Terminate random production servers
- Buy more capacity
- Disable alerts to avoid noise
> Without a measurable steady state you can't tell whether the system tolerated the fault.
```

## Go deeper

- [AWS Fault Injection Service](https://docs.aws.amazon.com/fis/latest/userguide/what-is.html)
- [Azure Chaos Studio](https://learn.microsoft.com/azure/chaos-studio/chaos-studio-overview)
- [AWS Resilience Hub](https://docs.aws.amazon.com/resilience-hub/latest/userguide/what-is.html)
