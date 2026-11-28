---
day: 31
title: Messaging - queues and topics
summary: SQS and SNS versus Service Bus and Storage Queues, with the patterns that make distributed systems reliable.
time: 2.5 h
aws: [SQS, SNS, Amazon MQ]
azure: [Service Bus, Storage Queues]
exams: [SAA-C03, AZ-305]
---

## Why it matters

"Decouple the components" is one of the most frequent phrases in SAA-C03 and AZ-305 answers. Queues absorb spikes, isolate failures and let each part of a system scale on its own.

## Key concepts

| Need | AWS | Azure |
|---|---|---|
| Simple, massive-scale queue | SQS Standard (at-least-once, best-effort order) | Storage Queues (simple, cheap, 64 KB messages) |
| Ordered, exactly-once processing | SQS FIFO (message groups, deduplication) | Service Bus queues with **sessions** and duplicate detection |
| Pub/sub fan-out | SNS topics (→ SQS, Lambda, HTTP, email, SMS) + filter policies | Service Bus **topics and subscriptions** with filters |
| Enterprise broker protocols (AMQP, JMS, MQTT) | Amazon MQ (ActiveMQ, RabbitMQ) | Service Bus (AMQP 1.0, JMS 2.0 in Premium) |
| Poison messages | Dead-letter queue (redrive policy, redrive to source) | Dead-letter sub-queue (automatic on max delivery count, TTL) |
| Delayed delivery | Delay queues / message timers (up to 15 min) | Scheduled messages (any time) |
| Large payloads | S3 + extended client library (claim check) | Premium supports large messages (up to 100 MB); claim check pattern |

- **Visibility timeout (SQS) / peek-lock (Service Bus):** a received message is hidden while a consumer works on it; if the consumer doesn't delete/complete it in time, it reappears. Set the timeout longer than the processing time.
- **At-least-once delivery** means consumers must be **idempotent** (processing the same message twice has no extra effect).
- **SNS + SQS fan-out:** one event, many independent consumers each with their own queue (and their own retry and DLQ).

## Patterns to know

- **Queue-based load leveling:** a queue between a bursty front end and a slower back end.
- **Competing consumers:** many workers pull from one queue; scale workers on queue depth (KEDA in Container Apps/AKS, ASG on `ApproximateNumberOfMessagesVisible`, Lambda event source mapping).
- **Claim check:** store the big payload in S3/Blob and send a reference.
- **Priority queues:** separate queues per priority, more consumers on the high-priority one.

## Architect's lens

- Service Bus is the richer enterprise broker (transactions, sessions, topics, forwarding); Storage Queues are cheaper and simpler. AZ-305 questions often hinge on "ordering", "duplicate detection" or "> 80 GB queue size": these points decide between them.
- Always configure a **DLQ and an alarm on it**. Silent poison messages are a classic production incident.
- **Exam trap:** "orders must be processed exactly once in the order received" → SQS FIFO or Service Bus sessions, not SQS Standard.

## Hands-on lab

1. AWS: queue with a DLQ, then fan out from SNS:
   ```bash
   DLQ_URL=$(aws sqs create-queue --queue-name orders-dlq --query QueueUrl --output text)
   DLQ_ARN=$(aws sqs get-queue-attributes --queue-url $DLQ_URL --attribute-names QueueArn --query Attributes.QueueArn --output text)
   Q_URL=$(aws sqs create-queue --queue-name orders --attributes '{"VisibilityTimeout":"60","RedrivePolicy":"{\"deadLetterTargetArn\":\"'$DLQ_ARN'\",\"maxReceiveCount\":\"3\"}"}' --query QueueUrl --output text)
   aws sqs send-message --queue-url $Q_URL --message-body '{"orderId":1001}'
   aws sqs receive-message --queue-url $Q_URL --wait-time-seconds 10
   ```
   Receive the same message three more times without deleting it and confirm it lands in the DLQ.
2. Azure: Service Bus namespace, topic and two filtered subscriptions:
   ```bash
   az group create -n rg-day31 -l australiaeast
   az servicebus namespace create -g rg-day31 -n sb-day31-$RANDOM --sku Standard
   az servicebus topic create -g rg-day31 --namespace-name <NS> -n orders
   az servicebus topic subscription create -g rg-day31 --namespace-name <NS> --topic-name orders -n billing
   az servicebus topic subscription create -g rg-day31 --namespace-name <NS> --topic-name orders -n vip
   az servicebus topic subscription rule create -g rg-day31 --namespace-name <NS> --topic-name orders \
     --subscription-name vip -n onlyVip --filter-sql-expression "tier = 'gold'"
   ```
   Send messages with and without the `tier` property using **Service Bus Explorer** in the portal and check which subscriptions receive them.
3. Cleanup: delete both queues; `az group delete -n rg-day31 --yes`.

## Check yourself

```quiz
? A worker takes up to 5 minutes per SQS message, and messages are being processed twice. What is the likely cause?
- The queue is FIFO
* The visibility timeout is shorter than the processing time
- The DLQ is full
- Long polling is enabled
> If processing outlasts the visibility timeout, the message becomes visible again and another worker takes it.

? Messages for the same customer must be processed in order, but different customers can be processed in parallel, on Azure. What do you use?
- Storage Queues
* Service Bus with sessions, using the customer ID as the session ID
- Event Grid
- Event Hubs consumer groups
> Sessions provide FIFO per session while allowing parallelism across sessions.

? One order event must trigger email, billing and analytics independently, each with its own retries. Which AWS pattern?
- One SQS queue with three consumers
* SNS topic fanning out to three SQS queues
- Three Lambda functions polling the same queue
- Kinesis with one shard
> Fan-out gives each consumer its own queue, retry policy and DLQ.
```

## Go deeper

- [Amazon SQS developer guide](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html)
- [Service Bus vs Storage Queues](https://learn.microsoft.com/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted)
- [Queue-based load leveling](https://learn.microsoft.com/azure/architecture/patterns/queue-based-load-leveling)

---
day: 32
title: Events and streams
summary: EventBridge versus Event Grid for discrete events, and Kinesis/MSK versus Event Hubs for streams.
time: 2 h
aws: [EventBridge, EventBridge Pipes, EventBridge Scheduler, Kinesis Data Streams, MSK]
azure: [Event Grid, Event Hubs, Logic Apps]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Messages carry commands ("do this"). Events carry facts ("this happened"). Streams carry ordered flows of facts at scale. Mixing them up leads to the wrong service and a fragile design.

## Key concepts

| | Discrete events (reactive) | Event streams (telemetry, ordered) | Messages (commands, work items) |
|---|---|---|---|
| AWS | **EventBridge** (event buses, rules, schema registry, archive/replay, Pipes, Scheduler) | **Kinesis Data Streams**, **MSK** (Kafka) | SQS, SNS |
| Azure | **Event Grid** (system topics for Azure events, custom topics, namespaces with MQTT) | **Event Hubs** (partitions, consumer groups, capture, Kafka endpoint) | Service Bus, Storage Queues |
| Delivery | Push to targets with retries and DLQ | Consumers pull and track their own position (offset/checkpoint) | Consumer pulls; deleted when processed |
| Retention | Archive (EventBridge) | Days (Kinesis up to 365; Event Hubs up to 90 days Premium/Dedicated) | Until consumed (SQS up to 14 days) |

- **EventBridge rules** match on event patterns and route to 20+ target types, including other accounts' buses. **Pipes** connect a source (SQS, Kinesis, DynamoDB stream) to a target with filtering and enrichment, no code. **Scheduler** handles one-off and recurring schedules at scale.
- **Event Grid** routes Azure resource events (blob created, resource group changed) and custom events to Functions, Logic Apps, Service Bus, webhooks, with filtering and dead-lettering.
- **Stream partitions/shards** give ordering per key and parallelism across keys. Consumer groups let several apps read the same stream independently.

## Architect's lens

- Use **events** to keep services loosely coupled: the producer doesn't know who listens. Use **messages** when the sender needs the work done exactly by one handler.
- Use **streams** when you need replay, ordering, high throughput or multiple independent readers of the same data (analytics, fraud detection, CDC).
- Event payloads: keep them small and versioned; include an ID for idempotency. Consider "thin" events (ID + type) and let consumers fetch details.
- **Exam trap:** "react to new files uploaded to Blob Storage" → Event Grid (blob created) → Function. "Telemetry from 1 million devices, retain and replay 7 days" → Event Hubs / Kinesis.

## Hands-on lab

1. AWS: EventBridge rule on a custom bus that sends matching events to CloudWatch Logs:
   ```bash
   aws events create-event-bus --name shop
   aws logs create-log-group --log-group-name /aws/events/shop-orders
   aws events put-rule --name big-orders --event-bus-name shop \
     --event-pattern '{"source":["shop.orders"],"detail-type":["OrderPlaced"],"detail":{"total":[{"numeric":[">",100]}]}}'
   aws events put-targets --rule big-orders --event-bus-name shop \
     --targets Id=logs,Arn=arn:aws:logs:ap-southeast-2:<ACCOUNT_ID>:log-group:/aws/events/shop-orders
   aws events put-events --entries '[{"EventBusName":"shop","Source":"shop.orders","DetailType":"OrderPlaced","Detail":"{\"orderId\":1,\"total\":250}"}]'
   ```
   (The console adds the log group resource policy for you if you create the target there.)
2. Azure: subscribe a storage account's blob-created events to a webhook or a Function using **Events** on the storage account blade. Upload a file and inspect the event schema.
3. Write one paragraph: for your current or last work project, list two places where an event bus would remove a direct dependency.
4. Cleanup: delete the rule, targets, bus and log group; remove the Event Grid subscription.

## Check yourself

```quiz
? A finance team wants every new file in a Blob container to trigger processing within seconds, without polling. Which service delivers the event?
- Event Hubs
* Event Grid (BlobCreated system topic)
- Service Bus sessions
- Azure Monitor alerts
> Event Grid pushes resource events such as BlobCreated to handlers in near real time.

? A clickstream must be ingested at high volume, kept for 7 days, and read by three independent analytics apps. Which AWS service?
- SQS Standard
- EventBridge
* Kinesis Data Streams (or MSK)
- SNS
> Streams retain data and let multiple consumers read independently, each at its own position.

? Which EventBridge capability connects an SQS queue to a Step Functions workflow with filtering and enrichment and no glue code?
- Scheduler
- Archive
* Pipes
- Schema registry
> EventBridge Pipes link a source to a target with optional filtering and enrichment.
```

## Go deeper

- [Amazon EventBridge](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html)
- [Azure Event Grid](https://learn.microsoft.com/azure/event-grid/overview)
- [Choose between Azure messaging services](https://learn.microsoft.com/azure/service-bus-messaging/compare-messaging-services)

---
day: 33
title: APIs, gateways and customer identity
summary: API Gateway versus API Management, throttling, auth patterns, and Cognito versus Entra External ID.
time: 2.5 h
aws: [API Gateway (REST, HTTP, WebSocket), AppSync, Cognito, Lambda authorizers]
azure: [API Management, Microsoft Entra External ID, App Service authentication]
exams: [SAA-C03, AZ-305]
---

## Why it matters

APIs are the front door of modern systems and the place where security, throttling, versioning and monetisation are enforced. AZ-305 asks for "a solution for API integration"; SAA-C03 asks how to protect and scale APIs.

## Key concepts

| | AWS API Gateway | Azure API Management (APIM) |
|---|---|---|
| Types / tiers | REST APIs (full features), **HTTP APIs** (cheaper, faster, JWT auth), WebSocket APIs | Consumption, Developer, Basic/Standard/Premium (classic and v2 tiers) |
| Auth | IAM, Cognito user pools, JWT authorizers, Lambda authorizers, API keys + usage plans, mTLS | Policies: validate-jwt / validate-azure-ad-token, subscription keys, client certificates, managed identity to back ends |
| Throttling | Account/stage/method throttling, usage plans | rate-limit / quota policies (per key, per IP...) |
| Transformation | Mapping templates (REST) | Rich XML policies (set-header, rewrite-uri, cache, mock) |
| Private | Private APIs via VPC endpoints | Internal VNet mode / private endpoint, self-hosted gateway |
| Developer portal | Basic (via templates) | Built-in developer portal |
| GraphQL | AppSync | APIM GraphQL APIs (pass-through and synthetic) |
| Gen AI | — | AI gateway policies (token limits, semantic caching) for model endpoints |

- **Customer identity (CIAM):** **Amazon Cognito** user pools (sign-up/in, social and SAML federation, MFA, JWTs) ↔ **Microsoft Entra External ID** (external tenants, user flows). Azure AD B2C is closed to new customers since May 2025.
- **OAuth 2.0 / OIDC flows:** authorization code + PKCE (SPAs and mobile apps), client credentials (service-to-service). The API validates the access token's issuer, audience, expiry and scopes.

## Architect's lens

- Put the gateway in front of every public API: one place for auth, throttling, logging and WAF (API Gateway + AWS WAF; Front Door/App Gateway WAF + APIM).
- **HTTP APIs** are cheaper and simpler than REST APIs on AWS; choose REST only when you need its features (usage plans/API keys, request validation, caching, WAF integration directly, private APIs).
- APIM is also an **enterprise integration hub**: one catalogue across AWS, Azure and on-prem back ends with the self-hosted gateway.
- **Exam trap:** "partners each get a monthly request quota" → API Gateway usage plans + API keys / APIM products + subscriptions with quota policies.

## Hands-on lab

1. AWS: HTTP API in front of the Lambda from day 19:
   ```bash
   aws apigatewayv2 create-api --name day33 --protocol-type HTTP \
     --target arn:aws:lambda:ap-southeast-2:<ACCOUNT_ID>:function:day19
   aws lambda add-permission --function-name day19 --statement-id apigw --action lambda:InvokeFunction \
     --principal apigateway.amazonaws.com --source-arn "arn:aws:execute-api:ap-southeast-2:<ACCOUNT_ID>:<API_ID>/*"
   curl https://<API_ID>.execute-api.ap-southeast-2.amazonaws.com/
   ```
   Then add a throttle: `aws apigatewayv2 update-stage --api-id <API_ID> --stage-name '$default' --default-route-settings ThrottlingBurstLimit=5,ThrottlingRateLimit=2` and hammer it with a loop to see `429`s.
2. Azure: create an APIM Consumption instance (it takes a few minutes), import a sample API (`https://petstore3.swagger.io/api/v3/openapi.json`) and add a rate-limit policy:
   ```xml
   <inbound><base /><rate-limit calls="5" renewal-period="60" /></inbound>
   ```
3. Cleanup: delete the HTTP API; delete the APIM instance.

## Check yourself

```quiz
? You need the cheapest, lowest-latency AWS API front end for a Lambda backend with JWT authorization. Which API type?
* API Gateway HTTP API with a JWT authorizer
- API Gateway REST API with a Lambda authorizer
- Application Load Balancer
- AppSync
> HTTP APIs are designed for low-latency, low-cost proxying and support JWT authorizers natively.

? A public consumer app on Azure needs sign-up with email and social logins. Which service for a new project?
- Azure AD B2C
* Microsoft Entra External ID
- Entra ID workforce tenant with guest users
- API Management subscriptions
> External ID is Microsoft's CIAM platform for new customers; B2C closed to new customers in May 2025.

? Where should an architect enforce per-partner request quotas?
- In each microservice
* In the API gateway (usage plans or APIM products with quota policies)
- In the database
- In DNS
> Central gateways enforce quotas consistently and keep the logic out of services.
```

## Go deeper

- [Choose between REST and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)
- [API Management policies](https://learn.microsoft.com/azure/api-management/api-management-howto-policies)
- [Microsoft Entra External ID](https://learn.microsoft.com/entra/external-id/customers/overview-customers-ciam)

---
day: 34
title: Workflow orchestration and sagas
summary: Step Functions versus Durable Functions and Logic Apps, and how to keep data consistent across services.
time: 2 h
aws: [Step Functions, EventBridge Scheduler]
azure: [Durable Functions, Logic Apps]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Business processes span many services: take payment, reserve stock, ship, email. Without orchestration you get hidden chains of functions calling functions, and no one can tell where an order is stuck.

## Key concepts

| | AWS Step Functions | Azure Durable Functions | Azure Logic Apps |
|---|---|---|---|
| Style | State machine in JSON (Amazon States Language) or visual Workflow Studio | Code-first orchestrations (C#, JS/TS, Python, Java, PowerShell) | Low-code designer, 1,000+ connectors |
| Types | **Standard** (up to 1 year, exactly-once state transitions, audit history) and **Express** (high volume, up to 5 min, at-least-once) | Orchestrator, activity, entity functions; patterns: chaining, fan-out/fan-in, async HTTP, monitor, human interaction | Consumption (multi-tenant) and Standard (single-tenant, VNet) |
| Integrations | 200+ AWS services directly (SDK integrations), Map state for parallel items | Any code; bindings | SaaS connectors (Office 365, Salesforce, SAP) |
| Waiting for humans | Task token callbacks | `waitForExternalEvent` | Approval actions |

- **Saga pattern:** a long transaction split into local transactions, each with a **compensating action** (refund payment, release stock) if a later step fails. **Orchestration** (a central workflow) is easier to reason about; **choreography** (services reacting to events) is more decoupled but harder to trace.
- **Idempotency keys** let retries happen safely.

## Architect's lens

- Use **Step Functions Standard** for business processes needing audit history; **Express** for high-volume, short data processing (IoT, streaming transforms).
- Choose **Logic Apps** when the work is mostly integration with SaaS/enterprise systems and the team prefers low-code; **Durable Functions** when developers want workflows in code with unit tests.
- **Exam trap:** "coordinate multiple Lambda functions with retries, error handling and a visual workflow, least code" → Step Functions.

## Hands-on lab

1. AWS: create a Standard state machine that simulates an order saga with a Choice and a compensation step. In **Workflow Studio**, build: `ReserveStock (Pass)` → `ChargeCard (Pass with Result {"ok": false})` → `Choice: $.ok == true ?` → success `Ship (Pass)` / failure `ReleaseStock (Pass)` → `Fail`. Export the ASL JSON and save it in your notes repo.
2. Run it twice, editing `ChargeCard`'s result between runs, and look at the visual execution history.
3. Azure: create a Logic App (Consumption) with a Recurrence trigger and an HTTP action calling your day-33 API, then a Condition on the status code. Run it and view the run history.
4. Cleanup: delete the state machine and Logic App.

## Check yourself

```quiz
? A payment step fails after stock was reserved. In a saga, what should happen?
- Roll back with a distributed two-phase commit
* Run compensating actions such as releasing the reserved stock
- Retry forever
- Ignore it; eventual consistency will fix it
> Sagas replace distributed transactions with local transactions plus compensations.

? Which Step Functions workflow type suits a 6-month insurance claim process that waits for human approval?
* Standard workflow with a task token callback
- Express workflow
- A Lambda function with a long timeout
- EventBridge Scheduler alone
> Standard workflows run up to a year with full history; task tokens pause until a callback.

? A team must integrate Salesforce, SharePoint and SAP with minimal code on Azure. Which service?
- Durable Functions
* Logic Apps
- Event Hubs
- Azure Batch
> Logic Apps provides managed connectors for SaaS and enterprise systems in a low-code designer.
```

## Go deeper

- [AWS Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html)
- [Durable Functions patterns](https://learn.microsoft.com/azure/azure-functions/durable/durable-functions-overview)
- [Saga pattern](https://learn.microsoft.com/azure/architecture/patterns/saga)

---
day: 35
title: Microservices and cloud design patterns
summary: Strangler fig, CQRS, event sourcing, circuit breakers, retries and configuration management, plus the module review.
time: 2.5 h
aws: [AppConfig, Parameter Store, X-Ray, CloudMap, VPC Lattice]
azure: [App Configuration, Application Insights, Dapr in Container Apps]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Patterns are the vocabulary of architects. When you can name the pattern, you can explain a design in one sentence and spot its failure modes.

## Patterns worth memorising

| Pattern | Problem it solves | Cloud building blocks |
|---|---|---|
| **Strangler fig** | Replace a monolith gradually | ALB/APIM/Front Door routes some paths to new services |
| **Anti-corruption layer** | Protect a new model from a legacy one | Adapter service or APIM policies |
| **CQRS** | Reads and writes need different models or scale | Write to SQL/DynamoDB, project to a read store (search, cache, Cosmos DB) via streams/change feed |
| **Event sourcing** | Need full history and replay | Append-only store (Kinesis/Event Hubs/DynamoDB/Cosmos DB) + projections |
| **Retry with exponential backoff + jitter** | Transient failures | SDK retry config, Polly, resilience4j |
| **Circuit breaker** | Stop hammering a failing dependency | Library or service mesh; fallbacks |
| **Bulkhead** | One failure shouldn't sink everything | Separate pools, queues, reserved concurrency |
| **Throttling / rate limiting** | Protect shared resources | API gateway, token buckets in Redis |
| **Backends for frontends** | Different clients need different APIs | One gateway route/API per client type |
| **Sidecar / ambassador** | Cross-cutting concerns without code changes | Dapr, Envoy, App Mesh successors (ECS Service Connect, VPC Lattice) |
| **External configuration store** | Change config/feature flags without redeploys | AWS AppConfig (feature flags, safe rollout), Azure App Configuration (+ Key Vault references) |

- Note: **AWS App Mesh** reached end of support in September 2026. Use **ECS Service Connect**, **VPC Lattice** or an open-source mesh on EKS.

## Architect's lens

- Microservices are an organisational choice (independent teams and deployments), not a performance trick. A well-structured modular monolith is often the right first step.
- Every network hop needs a **timeout, a retry budget and observability**. Distributed tracing (X-Ray/CloudWatch Application Signals, Application Insights/OpenTelemetry) is not optional.
- **Exam trap:** "migrate a monolith incrementally with minimal risk" → strangler fig behind a load balancer or API gateway, not a big-bang rewrite.

## Hands-on lab: design exercise

Take a monolithic e-commerce app (catalogue, cart, orders, payments, notifications) and produce:

1. A target microservice map with each service's data store on AWS and on Azure.
2. The strangler sequence: which service you'd extract first and why (usually a leaf with clear boundaries, such as notifications).
3. Where you'd use events vs messages vs synchronous calls.
4. A feature flag rollout plan using AppConfig or App Configuration.

Draw it (draw.io, Excalidraw or on paper) and keep it for the capstone.

## Module review

Explain these in one sentence each: visibility timeout; Service Bus sessions; EventBridge vs SNS; Event Grid vs Event Hubs; HTTP API vs REST API; saga compensation; strangler fig.

## Check yourself

```quiz
? A company wants to move a monolith to microservices without a risky big-bang rewrite. Which pattern?
* Strangler fig, routing selected paths to new services over time
- Event sourcing
- Bulkhead
- Sidecar
> The strangler fig pattern replaces functionality piece by piece behind a routing layer.

? A downstream API is failing and your service keeps retrying, making things worse. Which pattern helps?
- Retry without limits
* Circuit breaker with a fallback
- CQRS
- Claim check
> A circuit breaker stops calls for a period after repeated failures and lets the dependency recover.

? AWS App Mesh is no longer supported. Which AWS options provide service-to-service connectivity for ECS services?
* ECS Service Connect or Amazon VPC Lattice
- AWS Proton
- Elastic Beanstalk
- AWS Cloud9
> Service Connect and VPC Lattice provide service discovery, routing and observability between services.
```

## Go deeper

- [Cloud design patterns (Azure Architecture Center)](https://learn.microsoft.com/azure/architecture/patterns/)
- [AWS Prescriptive Guidance: cloud design patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/introduction.html)
- [Azure App Configuration](https://learn.microsoft.com/azure/azure-app-configuration/overview)
