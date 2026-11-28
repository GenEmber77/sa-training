---
day: 46
title: Architecture documentation - C4, ADRs, NFRs and estimates
summary: How architects communicate: C4 diagrams, architecture decision records, NFR tables, risk registers and cost estimates.
time: 2.5 h
aws: [AWS Pricing Calculator, Well-Architected Tool]
azure: [Azure pricing calculator, Well-Architected Review]
project: p8
exams: [AZ-305]
---

## Why it matters

A design no one understands won't get built. Hiring managers for solution architect roles almost always ask to see a design document or to walk through one. This is where your years of engineering turn into architect-level communication.

## The minimum viable design document

1. **Context and goals** – problem, users, business drivers, success metrics.
2. **Requirements** – functional summary plus an **NFR table** (availability, RTO/RPO, latency, throughput, security/compliance, data residency, cost ceiling, operability).
3. **Constraints and assumptions** – existing contracts, skills, timelines, licences.
4. **Options considered** – 2–3 options with a trade-off table against the NFRs.
5. **Recommended architecture** – C4 diagrams, data flows, security model, deployment and DR.
6. **Decisions** – ADRs for the important choices.
7. **Cost estimate** – monthly, with assumptions and the main cost drivers.
8. **Risks, open questions, next steps.**

## C4 model in one minute

- **Level 1 – System context:** your system as one box, users and external systems around it.
- **Level 2 – Containers:** apps, APIs, databases, queues (deployable units), and how they talk.
- **Level 3 – Components:** the main parts inside one container (only when useful).
- **Deployment diagram:** where containers run on AWS/Azure (accounts/subscriptions, VPC/VNet, zones, regions).

Use provider icons only on deployment diagrams; keep context and container diagrams technology-light so business people can read them.

## Architecture Decision Record (ADR) template

```markdown
# ADR-007: Use Azure Container Apps for the order API
Status: Accepted (2026-12-01)
Context: The API must scale from 0 to 2,000 rps, the team has no Kubernetes experience, and ops headcount is 1.
Decision: Host on Azure Container Apps with KEDA HTTP scaling, min 1 replica in prod.
Alternatives: AKS (rejected: operational load), App Service (rejected: no scale-to-zero for non-prod, fewer event triggers).
Consequences: + low ops, revisions for canary releases. − less control over networking internals; Dapr knowledge needed.
```

## Architect's lens

- Write NFRs as **testable numbers**: "p95 < 300 ms at 500 rps", not "fast".
- Estimate costs with explicit assumptions (requests/month, GB stored, hours on). Show a low/expected/high range.
- Keep diagrams in Git as code where you can (Structurizr DSL, Mermaid, PlantUML, draw.io XML) so they're versioned with the design.

## Hands-on lab

1. Pick the 3-tier app from Project 2. Write its NFR table and two ADRs.
2. Draw C4 level 1 and 2 diagrams and an AWS deployment diagram. Then draw the Azure deployment diagram of the same containers.
3. Produce a cost estimate in both calculators and save the shareable links.
4. Save everything in a `design/` folder in your portfolio repo. You'll extend it in the capstone (Project 8).

## Check yourself

```quiz
? Which C4 diagram shows deployable units such as web apps, APIs, databases and queues?
- System context
* Container
- Component
- Code
> Container diagrams show the applications and data stores that make up the system and how they communicate.

? Which is a well-written non-functional requirement?
- The system must be fast and secure
* 99.9% of checkout requests complete in under 400 ms at 300 requests per second
- The system should use microservices
- The system must run on AWS
> Good NFRs are measurable and testable.

? What belongs in an ADR?
* Context, the decision, alternatives considered and consequences
- Only the final architecture diagram
- The full source code
- Meeting minutes
> ADRs capture why a decision was made, so future teams understand the trade-offs.
```

## Go deeper

- [The C4 model](https://c4model.com/)
- [Architecture decision records](https://adr.github.io/)
- [AWS Pricing Calculator](https://calculator.aws/)

---
day: 47
title: AI and generative AI architectures
summary: Amazon Bedrock versus Microsoft Foundry, RAG reference architecture, vector stores, guardrails, security and cost.
time: 2.5 h
aws: [Amazon Bedrock, Bedrock Knowledge Bases, Bedrock Guardrails, Bedrock AgentCore, SageMaker AI, OpenSearch Serverless]
azure: [Microsoft Foundry, Foundry Models (Azure OpenAI), Azure AI Search, Foundry Agent Service, Azure Machine Learning]
exams: [AZ-305]
---

## Why it matters

Almost every architect role posted in 2026 mentions generative AI. Clients ask how to add AI safely to their systems, and the architecture questions are the same as always: data access, identity, network isolation, cost, reliability and evaluation. It also lines up with your move towards the Master of AI.

## Key concepts

| Layer | AWS | Azure |
|---|---|---|
| Managed foundation models | **Amazon Bedrock** (Anthropic Claude, Amazon Nova, Meta Llama, Mistral and others) | **Microsoft Foundry** (formerly Azure AI Foundry) with Foundry Models, including Azure OpenAI and partner models such as Anthropic Claude |
| RAG building blocks | Bedrock Knowledge Bases (managed chunking, embeddings, vector store) | Azure AI Search (vector + hybrid + semantic ranking), "add your data" in Foundry |
| Vector stores | OpenSearch Serverless, Aurora PostgreSQL pgvector, S3 Vectors, MemoryDB | Azure AI Search, Cosmos DB vector search, PostgreSQL pgvector |
| Agents | Bedrock Agents, **Bedrock AgentCore** (runtime, memory, gateway, identity) | **Foundry Agent Service** |
| Safety | Bedrock Guardrails (content filters, PII redaction, grounding checks) | Azure AI Content Safety, Foundry guardrails |
| Custom ML | SageMaker AI | Azure Machine Learning |
| Gateway, quotas | API Gateway + Lambda, cross-region inference profiles | APIM AI gateway (token limits, semantic caching, load balancing across deployments) |

### RAG reference architecture

1. **Ingest:** documents from S3/Blob/SharePoint → chunk → embed → store vectors with metadata and access-control tags.
2. **Query:** user asks → authenticate (Cognito/Entra) → retrieve top-k chunks the user is allowed to see (filter on ACL metadata) → build prompt → call the model → apply guardrails → return answer with citations.
3. **Operate:** log prompts and responses (with PII controls), evaluate answer quality offline and online, track tokens per user/tenant, cache frequent answers.

## Architect's lens

- **Data security first:** private endpoints/VPC endpoints to the model service, managed identities/IAM roles, no training on your data (both providers' enterprise terms), document-level authorisation in retrieval.
- **Cost is per token:** pick the smallest model that meets quality, use prompt caching, batch inference for offline jobs, set quotas per tenant.
- **Reliability:** model endpoints have quotas and regional capacity; use cross-region inference (Bedrock) or multiple deployments behind APIM (Azure), with retries and fallbacks.
- **Evaluate continuously:** a test set of questions with expected answers; measure groundedness and relevance before each change.

## Hands-on lab: minimal RAG on both clouds

1. AWS: in the Bedrock console, enable access to a model in `ap-southeast-2` (or a cross-region inference profile), create a **Knowledge Base** over an S3 bucket with 5–10 PDFs (for example, your study notes), and test questions in the console. Then call it from the CLI:
   ```bash
   aws bedrock-agent-runtime retrieve-and-generate --input '{"text":"What is static stability?"}' \
     --retrieve-and-generate-configuration '{"type":"KNOWLEDGE_BASE","knowledgeBaseConfiguration":{"knowledgeBaseId":"<KB_ID>","modelArn":"<MODEL_OR_PROFILE_ARN>"}}'
   ```
2. Azure: in Microsoft Foundry, create a project, deploy a chat model, connect an Azure AI Search index built from the same documents (the "add your data" wizard), and test in the playground.
3. Compare: setup time, answer quality, citations, and how you'd restrict documents per user.
4. Cleanup: delete the Knowledge Base **and its vector store** (OpenSearch Serverless collections bill hourly), the Search service and the Foundry deployment.

## Check yourself

```quiz
? Users must only receive answers grounded in documents they are allowed to read. Where is this enforced?
- In the prompt text only
* In retrieval, by filtering chunks on access-control metadata tied to the user's identity
- By the model provider automatically
- By encrypting the vector store
> The model only sees what retrieval gives it, so authorisation must happen at retrieval time.

? A company hits model throughput limits in one region during peaks. What is a common AWS mitigation?
* Use a Bedrock cross-region inference profile
- Switch to a larger EC2 instance
- Increase the Lambda timeout
- Cache everything in S3
> Cross-region inference routes requests across regions in a geography to use more capacity.

? On Azure, which component can enforce token quotas per consumer and spread calls across several model deployments?
- Azure Front Door
* Azure API Management AI gateway policies
- Azure Firewall
- Event Grid
> APIM's AI gateway capabilities include token limits, load balancing and semantic caching for model endpoints.
```

## Go deeper

- [What is Amazon Bedrock?](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html)
- [What is Microsoft Foundry?](https://learn.microsoft.com/azure/foundry/what-is-foundry)
- [RAG in Azure AI Search](https://learn.microsoft.com/azure/search/retrieval-augmented-generation-overview)

---
day: 48
title: Case study - global e-commerce platform on AWS
summary: Work through a full design: requirements, options, architecture, security, DR and cost, the way an interview or exam scenario expects.
time: 3 h
aws: [CloudFront, WAF, ALB, ECS Fargate, Aurora Global Database, DynamoDB, ElastiCache, SQS, EventBridge, Cognito]
azure: []
exams: [SAA-C03, SAP-C02]
---

## The brief

*KainanMart* sells groceries online in the Philippines and Australia. Today: one PHP monolith on three VMs, MySQL, frequent outages during sales. Targets for the new platform:

- 99.95% availability; survive an AZ outage with no data loss; survive a regional outage with RPO ≤ 1 minute, RTO ≤ 30 minutes.
- p95 page load < 1.5 s in Manila and Sydney; 20× traffic spikes during "11.11" sales.
- PCI DSS: card data handled by a payment provider (tokenised); personal data stays in Australia or the Philippines region chosen.
- Two-person ops team. Budget sensitive.

## Walkthrough

1. **Clarify:** which region is primary (closest to most customers and compliant)? Here: `ap-southeast-2` primary with Manila users served through CloudFront edge locations; DR in `ap-southeast-4` (Melbourne) to keep data onshore. (If data must stay in the Philippines, note AWS's region availability and discuss options.)
2. **Edge:** Route 53 → CloudFront (static assets, cached product pages) with AWS WAF (managed rules, bot control, rate limits) → ALB (origin locked to CloudFront).
3. **Compute:** strangle the monolith (day 35). New services (catalogue, cart, checkout, orders) on **ECS Fargate** across 3 AZs with target tracking + scheduled scale-out before sales.
4. **Data:** orders and customers in **Aurora MySQL** (familiar engine) with **Global Database** to Melbourne (RPO ~1 s); cart in **DynamoDB** (on-demand, TTL for abandoned carts); catalogue cache in **ElastiCache (Valkey)**; product search in OpenSearch.
5. **Integration:** checkout publishes `OrderPlaced` to **EventBridge**; fulfilment, email and analytics consume via their own **SQS** queues with DLQs. Payments via the provider's hosted fields (card data never touches the platform: PCI scope shrinks).
6. **Identity:** Cognito user pools for customers; IAM Identity Center for staff; task roles for services.
7. **Security:** private subnets, VPC endpoints, KMS CMKs, Secrets Manager, GuardDuty/Security Hub org-wide, CloudTrail to a log archive account.
8. **Operations:** CloudWatch + Application Signals, alarms on SLOs, CodePipeline or GitHub Actions with canary deploys; IaC with CDK.
9. **DR:** warm standby in Melbourne: Aurora secondary, DynamoDB global tables, ECS services at minimum size, Route 53 ARC routing controls for failover; quarterly drills.
10. **Cost levers:** Compute Savings Plan for the baseline, Fargate Spot for async workers, CloudFront caching to cut origin load, S3 lifecycle on logs.

## Your task

1. Draw the deployment diagram (both regions).
2. Write three ADRs: Aurora vs DynamoDB for orders; ECS Fargate vs EKS; warm standby vs pilot light.
3. Produce a cost estimate for normal months and sale months.
4. List the top five risks.

## Check yourself

```quiz
? Why lock the ALB so it only accepts traffic from CloudFront?
* So attackers can't bypass the WAF and caching at the edge
- To lower ALB cost
- Because ALBs can't be public
- To enable HTTP/3
> If the origin is open, attackers can hit it directly and skip edge protections.

? Which choice best meets "regional outage RPO ≤ 1 minute" for the orders database?
- Daily snapshots copied to another region
* Aurora Global Database with a secondary cluster in the DR region
- RDS Multi-AZ in one region
- DynamoDB backups
> Aurora Global Database replicates storage across regions with typical lag under a second.

? How does using the payment provider's hosted fields help with PCI DSS?
* Card data never enters your systems, which greatly reduces PCI scope
- It removes the need for HTTPS
- It encrypts the database automatically
- It makes the site faster
> Tokenisation by the provider keeps cardholder data out of your environment.
```

## Go deeper

- [AWS reference architecture diagrams](https://aws.amazon.com/architecture/reference-architecture-diagrams/)
- [Route 53 Application Recovery Controller](https://docs.aws.amazon.com/r53recovery/latest/dg/what-is-route53-recovery.html)
- [SAP-C02 exam guide](https://docs.aws.amazon.com/aws-certification/latest/solutions-architect-professional-02/solutions-architect-professional-02.html)

---
day: 49
title: Case study - enterprise landing zone and hybrid app on Azure
summary: Design an Azure landing zone and migrate a hybrid line-of-business app, mapped to the AZ-305 domains.
time: 3 h
aws: []
azure: [Management groups, Azure Policy, Hub-spoke or Virtual WAN, ExpressRoute, App Service, Azure SQL MI, Front Door, Entra ID, Azure Monitor, Azure Backup, Site Recovery]
exams: [AZ-305, AZ-104]
---

## The brief

*Bayani Insurance* (head office in Sydney, operations centre in Cebu) is moving its claims system to Azure:

- .NET 8 web app + REST API, SQL Server 2019 with SQL Agent jobs and cross-database queries, a nightly batch that reads files from an on-prem file share.
- Staff sign in with on-prem AD; customers use a portal with email sign-up.
- Requirements: 99.95% availability, RPO 15 minutes / RTO 4 hours for regional failure, data must stay in Australia, all traffic private where possible, central security monitoring, cost visibility per department.

## Walkthrough mapped to AZ-305 domains

**Identity, governance and monitoring (25–30%)**
- Entra Connect (password hash sync) for staff; Conditional Access requiring MFA and compliant devices; PIM for admins.
- Customer portal on **Entra External ID**.
- Management groups per CAF: Platform (Identity, Management, Connectivity) + Landing Zones (Corp, Online). Policies: allowed locations = Australia East/Southeast, require tags `costCentre`/`owner`, deny public IPs in Corp, deploy diagnostic settings to the central Log Analytics workspace, Defender for Cloud plans on.
- Monitoring: Azure Monitor + Application Insights; Sentinel for security.

**Data storage (20–25%)**
- SQL Server with SQL Agent and cross-DB queries → **Azure SQL Managed Instance** (Business Critical for zone redundancy and in-region HA).
- Claims documents → Blob Storage (ZRS, versioning, immutable policy for regulated records, lifecycle to cool/cold).
- Nightly file feed → Azure Files with **Azure File Sync** on-prem, or replace with direct Blob uploads.

**Business continuity (15–20%)**
- SQL MI **failover group** to Australia Southeast (RPO ≈ seconds, well inside 15 minutes).
- App Service in both regions (secondary at minimum scale) behind **Front Door**; GZRS (or object replication) for documents.
- Azure Backup for long-term retention; **Site Recovery** for any remaining VMs.

**Infrastructure (30–35%)**
- Network: hub-spoke (or Virtual WAN) with Azure Firewall, ExpressRoute to Sydney office with VPN backup, Cebu via VPN or SD-WAN into the hub; private endpoints + private DNS zones in the hub.
- App: **App Service** (zone-redundant Premium v3 / v4) with VNet integration and private endpoint; Front Door Premium with WAF and Private Link to App Service.
- Batch: Container Apps job or Functions on a schedule.
- Migration: Azure Migrate assessment; database via Azure DMS / managed instance link; app redeployed through GitHub Actions with deployment slots.

## Your task

1. Draw the landing zone hierarchy and the network topology.
2. Write the policy list with effects (deny/audit/deployIfNotExists).
3. Explain in one paragraph each why you chose SQL MI over SQL Database and App Service over AKS.
4. List what you would test in the first DR drill.

## AZ-305 exam strategy

- Read the case study requirements first, then the questions; many questions reuse the same scenario.
- Watch for "minimise administrative effort", "minimise cost" and "must support X feature": they decide between close options (SQL Database vs MI, Storage Queues vs Service Bus).
- Microsoft Learn is available during the exam as an open-book resource (check the current exam rules), but searching is slow, so use it only to confirm details.
- Take the [AZ-305 practice exam](../practice/az-305.html), which includes a case study in the same format.

## Check yourself

```quiz
? Which Azure SQL option supports SQL Agent jobs and cross-database queries as a PaaS service?
* Azure SQL Managed Instance
- Azure SQL Database single database
- Azure SQL Database elastic pool
- Azure Database for PostgreSQL
> Managed Instance offers instance-scoped features close to on-prem SQL Server.

? How do you stop anyone creating resources outside Australia across all subscriptions?
- RBAC Reader role
* Azure Policy "Allowed locations" with deny effect at the top management group
- Tags on each resource group
- An NSG rule
> Policy at management group scope inherits to every subscription below it.

? Front Door must reach an App Service that has public network access disabled. What connects them?
* Front Door Premium with a Private Link origin to the App Service
- VNet peering
- A NAT Gateway
- Traffic Manager
> Front Door Premium supports Private Link origins, keeping the app off the public internet.
```

## Go deeper

- [AZ-305 study guide](https://learn.microsoft.com/credentials/certifications/resources/study-guides/az-305)
- [Baseline zone-redundant web app (Azure)](https://learn.microsoft.com/azure/architecture/web-apps/app-service/architectures/baseline-zone-redundant)
- [Azure landing zone design areas](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/design-areas)

---
day: 50
title: Interview readiness and your next 30 days
summary: A framework for system design interviews, behavioural stories, a final self-assessment and a plan for the exams and portfolio.
time: 3 h
aws: [All]
azure: [All]
exams: [SAA-C03, AZ-104, AZ-305, SAP-C02]
---

## Why it matters

You've covered the breadth. Now package it so you can show it: in a 45-minute design interview, in a portfolio, and in the exams.

## The design interview framework (45 minutes)

1. **Clarify (5 min):** users, scale (requests/s, data size, growth), NFRs (availability, latency, RTO/RPO), constraints (compliance, region, budget, team skills). Write them down where the interviewer can see.
2. **High-level design (10 min):** draw the main boxes: edge, compute, data, integration, identity. Name managed services on the cloud they prefer.
3. **Deep dive (15 min):** pick the riskiest part (data model, scaling the write path, DR) and go deep. Show numbers (back-of-envelope capacity).
4. **Trade-offs (10 min):** cost vs resilience, consistency vs latency, build vs buy. Offer an alternative and why you didn't choose it.
5. **Wrap up (5 min):** risks, what you'd monitor, how you'd evolve it.

## Behavioural stories (STAR)

Prepare 6 stories from your 19 years: a design you led, a production incident you fixed, a disagreement with a stakeholder, a cost saving, a migration, a time you were wrong. Use **S**ituation, **T**ask, **A**ction, **R**esult with numbers.

## Final self-assessment

Score 1–5, honestly:

| Area | Can I design it on AWS? | On Azure? |
|---|---|---|
| Identity and access (roles, managed identities, federation) | | |
| Network (hub-spoke/TGW, private endpoints, hybrid DNS) | | |
| Compute choice (VM, containers, serverless) | | |
| Data choice (relational, NoSQL, cache, analytics) | | |
| Integration (queues, events, streams, APIs, workflows) | | |
| Operations (observability, IaC, CI/CD, governance, cost) | | |
| Resilience (HA math, DR strategies, testing) | | |
| Migration (7 Rs, tools, waves) | | |

Anything under 4 → revisit that module's day pages and quiz.

## Your next 30 days

- **Week 1:** if you haven't sat **SAA-C03** yet, score 80% or more on the [SAA-C03 practice exam](../practice/saa-c03.html) and the official practice set, then book it.
- **Week 2:** AZ-104 hands-on labs (Microsoft Learn sandbox paths) and the [AZ-104 practice exam](../practice/az-104.html); book **AZ-104**.
- **Weeks 3–4:** AZ-305 learning path, Microsoft's practice assessment and the [AZ-305 practice exam](../practice/az-305.html); book **AZ-305**.
- **Ongoing:** publish your capstone (Project 8) on GitHub with diagrams and ADRs; write one LinkedIn post per completed project; aim for **SAP-C02** after 3–6 months of applying this in real work.

## Check yourself

```quiz
? What should you do first in a system design interview?
* Clarify requirements, scale and constraints
- Draw the database schema
- Name as many services as possible
- Discuss Kubernetes
> Designs are judged against requirements; clarifying them first steers everything else.

? An interviewer asks why you didn't choose multi-region active/active. What's the strongest answer?
- It's too new
* The stated RTO/RPO is met by warm standby at much lower cost and complexity; active/active is an option if requirements tighten
- AWS doesn't support it
- I've never done it
> Tie the decision to requirements and cost, and show you know the alternative.

? Which is the best evidence of architect skill for a hiring manager?
- A list of services you've heard of
* A published design with NFRs, diagrams, ADRs, trade-offs and a cost estimate
- The number of certifications only
- Lines of code written
> A complete design package shows judgement and communication, which certifications alone can't.
```

## Go deeper

- [AWS Certified Solutions Architect – Professional](https://docs.aws.amazon.com/aws-certification/latest/solutions-architect-professional-02/solutions-architect-professional-02.html)
- [AZ-104 study guide](https://learn.microsoft.com/credentials/certifications/resources/study-guides/az-104)
- [Azure Architecture Center: architecture styles](https://learn.microsoft.com/azure/architecture/guide/architecture-styles/)
