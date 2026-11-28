---
day: 26
title: Relational databases - RDS, Aurora and Azure SQL
summary: Managed relational options on both clouds, service tiers, scaling patterns and when to pick which engine.
time: 2.5 h
aws: [RDS, Aurora, Aurora Serverless v2, RDS Proxy]
azure: [Azure SQL Database, SQL Managed Instance, Azure Database for PostgreSQL, Azure Database for MySQL]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Most business systems still run on a relational database, and the database is usually the hardest part to scale and fail over. AZ-305 has a full objective on recommending relational tiers, and SAA-C03 is full of RDS/Aurora questions.

## Key concepts

| Need | AWS | Azure |
|---|---|---|
| Managed open-source engines | RDS for PostgreSQL/MySQL/MariaDB | Azure Database for PostgreSQL / MySQL **Flexible Server** |
| Cloud-native high-performance engine | **Aurora** (PostgreSQL/MySQL-compatible, 6 copies across 3 AZs, up to 15 replicas) | **Azure SQL Database Hyperscale** (up to 128 TB, fast scale, named replicas) |
| SQL Server, near-full compatibility | RDS for SQL Server, RDS Custom | **Azure SQL Managed Instance** (instance-level features: SQL Agent, cross-db queries, CLR) |
| Oracle | RDS for Oracle, RDS Custom | Oracle Database@Azure, or VMs |
| Auto-pausing / variable load | Aurora Serverless v2 (ACUs; can scale to 0) | Azure SQL Database **serverless** (auto-pause), Flexible Server burstable tiers |
| Many small databases with shared capacity | Aurora/RDS with multiple schemas | Azure SQL **elastic pools** |
| Connection pooling | RDS Proxy | Built-in pooler (PgBouncer) on PostgreSQL Flexible Server |

- **Azure SQL Database purchasing models:** **vCore** (General Purpose, Business Critical, Hyperscale; choose compute and storage separately; Azure Hybrid Benefit applies) or **DTU** (bundled Basic/Standard/Premium). vCore is the modern default.
- **Read scaling:** RDS/Aurora read replicas (asynchronous); Azure SQL read scale-out on Business Critical/Premium, Hyperscale named replicas, geo-replicas.
- **Write scaling:** scale up, then partition/shard (Aurora Limitless Database for PostgreSQL, elastic clusters (Citus) in Azure Database for PostgreSQL, application sharding).

## Architect's lens

- **Lift-and-shift SQL Server with instance features** → SQL Managed Instance. **New cloud app on SQL Server** → Azure SQL Database. **Needs OS access** → SQL Server on VM.
- Aurora's storage layer is shared across replicas, so replicas lag in milliseconds and failover is fast. Use Aurora when you need RDS-style management plus better HA and read scale.
- Choose PostgreSQL by default for new open-source workloads on either cloud unless the team has strong MySQL expertise.
- **Exam trap:** "unpredictable usage, dev/test databases idle most of the day" → Aurora Serverless v2 / Azure SQL Database serverless.

## Hands-on lab

1. Azure: serverless Azure SQL Database with Entra-only authentication:
   ```bash
   az group create -n rg-day26 -l australiaeast
   ME=$(az ad signed-in-user show --query userPrincipalName -o tsv); MEID=$(az ad signed-in-user show --query id -o tsv)
   az sql server create -g rg-day26 -n sql-day26-$RANDOM -l australiaeast --enable-ad-only-auth \
     --external-admin-principal-type User --external-admin-name $ME --external-admin-sid $MEID
   az sql db create -g rg-day26 -s <SERVER> -n appdb --edition GeneralPurpose --compute-model Serverless \
     --family Gen5 --capacity 2 --auto-pause-delay 60
   ```
2. AWS: create a small Aurora PostgreSQL Serverless v2 cluster in the console (Easy create → Aurora PostgreSQL → Serverless v2, min 0 or 0.5 ACU, max 2 ACU), with credentials managed in Secrets Manager.
3. Connect to each with a client (Azure Data Studio/`psql`/VS Code), create a table, insert rows, and look at the monitoring graphs for CPU/ACU.
4. Cleanup: delete the Aurora cluster (skip final snapshot) and `az group delete -n rg-day26 --yes`.

## Check yourself

```quiz
? A company migrates SQL Server databases that use SQL Agent jobs and cross-database queries, and wants a PaaS service. Which Azure option?
- Azure SQL Database single database
* Azure SQL Managed Instance
- Azure Database for PostgreSQL
- Cosmos DB
> Managed Instance offers near-100% compatibility with instance-scoped features such as SQL Agent.

? A reporting workload is overloading the primary RDS PostgreSQL database with reads. What is the simplest fix?
* Add a read replica and point reports at it
- Enable Multi-AZ
- Increase storage size
- Move to DynamoDB
> Read replicas offload read traffic. Multi-AZ standbys (non-readable in the classic deployment) are for failover, not reads.

? Which Azure SQL Database tier supports databases up to 128 TB with rapid scale and named replicas?
- General Purpose
- Business Critical
* Hyperscale
- Basic (DTU)
> Hyperscale separates compute from a distributed storage layer, enabling very large databases and fast scaling.
```

## Go deeper

- [Amazon Aurora overview](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/CHAP_AuroraOverview.html)
- [Azure SQL Database vs Managed Instance](https://learn.microsoft.com/azure/azure-sql/azure-sql-iaas-vs-paas-what-is-overview)
- [vCore purchasing model](https://learn.microsoft.com/azure/azure-sql/database/service-tiers-vcore)

---
day: 27
title: NoSQL - DynamoDB and Cosmos DB
summary: Partition key design, capacity modes, consistency levels and global replication on both flagship NoSQL services.
time: 2.5 h
aws: [DynamoDB, Global tables, DAX, Streams]
azure: [Cosmos DB, Request units, Consistency levels, Change feed]
exams: [SAA-C03, AZ-305]
---

## Why it matters

When you need single-digit-millisecond reads at any scale, the answer is DynamoDB or Cosmos DB. They reward good data modelling and punish bad partition keys.

## Key concepts

| | DynamoDB | Cosmos DB |
|---|---|---|
| Data model | Key-value / document; tables, items | Multi-model: NoSQL (document), MongoDB, Cassandra, Gremlin and Table APIs |
| Keys | Partition key (+ optional sort key) | Partition key (logical partitions up to 20 GB each); hierarchical partition keys |
| Capacity | On-demand or provisioned RCUs/WCUs with auto scaling | Request units (RU/s): provisioned (manual/autoscale), serverless |
| Secondary access patterns | GSIs (any keys, eventually consistent), LSIs (same partition key, defined at creation) | Indexes all properties by default (tunable index policy) |
| Consistency | Eventually consistent or strongly consistent reads (single region) | **5 levels:** strong, bounded staleness, session (default), consistent prefix, eventual |
| Multi-region | Global tables (active-active, last writer wins; multi-region strong consistency option) | Multi-region writes, automatic failover, conflict resolution policies |
| Change capture | DynamoDB Streams / Kinesis | Change feed |
| Caching | DAX (in-memory, microseconds) | Integrated cache (dedicated gateway) |

- **Hot partitions:** all traffic on one key value overloads one partition. Choose high-cardinality keys that spread both storage and request load (userId, deviceId, orderId), and add a suffix to spread write-heavy keys.
- **Single-table design** (DynamoDB) models multiple entity types in one table using composite keys, driven by access patterns.

## Architect's lens

- **Model from access patterns first.** List every query the app needs, then design keys. NoSQL doesn't do ad hoc joins well; if the queries are unknown, a relational database or a search index may be the better fit.
- **Cosmos DB consistency trade-off:** stronger = higher latency and RU cost and less availability during regional issues; **session** is the sweet spot for most user-facing apps (read-your-own-writes).
- DynamoDB on-demand is ideal for new or spiky tables; switch to provisioned + auto scaling once traffic is steady and predictable, for lower cost.
- **Exam trap:** "single-digit millisecond latency at any scale, serverless, key-value" → DynamoDB. "Microsecond read latency" → DAX.

## Hands-on lab

1. AWS: create an on-demand table with a GSI and query both:
   ```bash
   aws dynamodb create-table --table-name Orders --billing-mode PAY_PER_REQUEST \
     --attribute-definitions AttributeName=pk,AttributeType=S AttributeName=sk,AttributeType=S AttributeName=status,AttributeType=S \
     --key-schema AttributeName=pk,KeyType=HASH AttributeName=sk,KeyType=RANGE \
     --global-secondary-indexes '[{"IndexName":"byStatus","KeySchema":[{"AttributeName":"status","KeyType":"HASH"},{"AttributeName":"sk","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}]'
   aws dynamodb put-item --table-name Orders --item '{"pk":{"S":"CUST#42"},"sk":{"S":"ORDER#2026-11-28#1001"},"status":{"S":"PAID"},"total":{"N":"129.90"}}'
   aws dynamodb query --table-name Orders --key-condition-expression "pk = :c" --expression-attribute-values '{":c":{"S":"CUST#42"}}'
   aws dynamodb query --table-name Orders --index-name byStatus --key-condition-expression "#s = :p" \
     --expression-attribute-names '{"#s":"status"}' --expression-attribute-values '{":p":{"S":"PAID"}}'
   ```
2. Azure: serverless Cosmos DB account, database and container:
   ```bash
   az group create -n rg-day27 -l australiaeast
   az cosmosdb create -g rg-day27 -n cosmos-day27-$RANDOM --capabilities EnableServerless --default-consistency-level Session
   az cosmosdb sql database create -g rg-day27 -a <ACCOUNT> -n shop
   az cosmosdb sql container create -g rg-day27 -a <ACCOUNT> -d shop -n orders --partition-key-path /customerId
   ```
   Add items in **Data Explorer** and run `SELECT * FROM c WHERE c.customerId = "42"`. Note the RU charge shown for each query.
3. Cleanup: `aws dynamodb delete-table --table-name Orders`; `az group delete -n rg-day27 --yes`.

## Check yourself

```quiz
? A DynamoDB table uses "date" as its partition key and throttles every day at midnight. Why?
- On-demand mode doesn't support high traffic
* All writes for a day hit one partition key value, creating a hot partition
- The table needs an LSI
- Streams are disabled
> Low-cardinality or time-based partition keys concentrate traffic; choose keys that spread load.

? Which Cosmos DB consistency level guarantees a user always reads their own writes, with low latency and cost?
- Strong
- Bounded staleness
* Session
- Eventual
> Session consistency is scoped to a client session and is the default for good reason.

? A gaming leaderboard on DynamoDB needs microsecond read latency for hot items. What do you add?
* DynamoDB Accelerator (DAX)
- A Global Secondary Index
- Global tables
- S3 caching
> DAX is an in-memory cache in front of DynamoDB that reduces read latency to microseconds.
```

## Go deeper

- [DynamoDB best practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [Cosmos DB partitioning](https://learn.microsoft.com/azure/cosmos-db/partitioning-overview)
- [Cosmos DB consistency levels](https://learn.microsoft.com/azure/cosmos-db/consistency-levels)

---
day: 28
title: Caching and in-memory data
summary: ElastiCache, MemoryDB and DAX versus Azure Managed Redis, plus caching strategies and CDN caching.
time: 2 h
aws: [ElastiCache (Valkey, Redis OSS, Memcached), MemoryDB, DAX, CloudFront]
azure: [Azure Managed Redis, Front Door caching, Cosmos DB integrated cache]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Caching is the cheapest performance win in architecture and a frequent exam answer for "reduce database load" or "improve response time". It also introduces staleness, so you must choose a strategy deliberately.

## Key concepts

- **Cache-aside (lazy loading):** app reads cache → on miss reads DB and populates cache with a TTL. Simple, resilient; first request is slow, data can be stale.
- **Write-through:** app writes DB and cache together. Cache is always fresh; writes are slower and unused data fills the cache.
- **TTL + eviction policy** (LRU/LFU) control memory use. Plan for **cache stampedes** (many misses at once): request coalescing, jittered TTLs, early refresh.
- **Session store, rate limiting, leaderboards, pub/sub, queues** are common Redis uses beyond caching.

| Need | AWS | Azure |
|---|---|---|
| Managed Redis-compatible cache | ElastiCache for **Valkey** or Redis OSS (cluster mode, Multi-AZ, serverless option) | **Azure Managed Redis** (Azure Cache for Redis is being retired: no new creation for new customers since April 2026, retirement in 2028; Enterprise tiers retire March 2027) |
| Durable primary in-memory database | MemoryDB (Multi-AZ transaction log) | Azure Managed Redis with persistence and active geo-replication |
| Simple multithreaded cache | ElastiCache for Memcached | — (use Managed Redis) |
| NoSQL-specific cache | DAX for DynamoDB | Cosmos DB integrated cache |
| Edge HTTP caching | CloudFront | Front Door |

## Architect's lens

- Cache the **expensive and frequently read, rarely changed** data: product catalogues, config, rendered pages, session tokens.
- Don't treat a cache as the source of truth unless the service is designed for durability (MemoryDB, Managed Redis with persistence).
- For new Azure designs, always say **Azure Managed Redis**. AZ-305 study material may still mention Azure Cache for Redis; the concepts carry over.
- **Exam trap:** "reduce read load on RDS for repeated identical queries, minimal code change" → ElastiCache cache-aside. "Repeated static content for global users" → CloudFront/Front Door, not Redis.

## Hands-on lab

1. AWS: create an ElastiCache **serverless** Valkey cache in your lab VPC (console: ElastiCache → Create → Serverless → Valkey). Connect from a Session Manager shell on an EC2 instance in the same VPC:
   ```bash
   sudo dnf -y install valkey || sudo dnf -y install redis6
   valkey-cli -h <ENDPOINT> --tls -p 6379 SET greeting "hello" EX 60
   valkey-cli -h <ENDPOINT> --tls -p 6379 TTL greeting
   ```
2. Write a 20-line cache-aside function in your favourite language (pseudo-code is fine): `get(key)` → `cache.get` → on miss `db.query` → `cache.set(key, value, ttl=300)`.
3. Azure: create an Azure Managed Redis instance in the portal (Balanced tier, smallest size), note the endpoint and the Entra ID authentication option, then delete it (it bills hourly).
4. Cleanup: delete the ElastiCache cache and the EC2 instance.

## Check yourself

```quiz
? Product pages are slow because the same catalogue query runs thousands of times a minute against the database. What's the best first step?
- Scale the database vertically
* Add a cache-aside layer with ElastiCache/Azure Managed Redis and a sensible TTL
- Switch to a NoSQL database
- Add more web servers
> Caching repeated reads removes most of the load cheaply.

? Which Azure service should a new design use for a managed Redis cache in late 2026?
- Azure Cache for Redis Standard
* Azure Managed Redis
- Azure Cache for Redis Enterprise
- Redis on a VM only
> Azure Cache for Redis tiers are retiring; Azure Managed Redis is Microsoft's recommended service for new and existing workloads.

? What is a risk of cache-aside caching?
- Every write is slower
* Data can be stale until the TTL expires or the key is invalidated
- The database can't be used directly
- It needs a CDN
> Cache-aside trades freshness for speed; invalidate on writes or keep TTLs short where freshness matters.
```

## Go deeper

- [Caching strategies for ElastiCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/Strategies.html)
- [Azure Managed Redis overview](https://learn.microsoft.com/azure/redis/overview)
- [Cache-aside pattern](https://learn.microsoft.com/azure/architecture/patterns/cache-aside)

---
day: 29
title: Analytics and data integration
summary: Streaming, ETL, data lakes and warehouses - Kinesis, Glue, Athena and Redshift versus Event Hubs, Data Factory, Fabric and Synapse.
time: 2.5 h
aws: [Kinesis Data Streams, Data Firehose, Glue, Athena, Redshift, EMR, Lake Formation, Managed Service for Apache Flink]
azure: [Event Hubs, Data Factory, Microsoft Fabric, Synapse Analytics, Azure Databricks, Stream Analytics, ADLS Gen2]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Every architecture eventually needs reporting, analytics or ML. AZ-305 asks you to "recommend a solution for data integration and data analysis"; SAA-C03 asks about streaming ingestion, serverless queries and data lakes. Your Business Analytics studies make this module a strength.

## Key concepts

| Layer | AWS | Azure |
|---|---|---|
| Streaming ingestion | Kinesis Data Streams, Amazon MSK (Kafka) | Event Hubs (Kafka-compatible endpoint) |
| Managed delivery to storage | Amazon Data Firehose | Event Hubs Capture, Fabric Eventstreams |
| Stream processing | Managed Service for Apache Flink | Stream Analytics, Fabric Real-Time Intelligence, Databricks |
| Data lake storage | S3 + Lake Formation (permissions) | ADLS Gen2 (hierarchical namespace) / OneLake |
| ETL / orchestration | Glue (Spark jobs, crawlers, Data Catalog), Step Functions, MWAA (Airflow) | Data Factory / Fabric Data Factory pipelines |
| Serverless SQL on the lake | Athena | Fabric SQL analytics endpoint, Synapse serverless SQL |
| Data warehouse | Redshift (provisioned/serverless) | Fabric Data Warehouse, Synapse dedicated SQL pools |
| Spark / Hadoop | EMR, Glue | Azure Databricks, Fabric Spark, HDInsight (prefer Databricks or Fabric for new designs) |
| BI | QuickSight | Power BI |
| Governance / catalog | Glue Data Catalog, Lake Formation, DataZone / SageMaker Catalog | Microsoft Purview |

- **Medallion architecture:** bronze (raw), silver (cleaned, conformed), gold (business-ready). Store as open table formats (Apache Iceberg on AWS, Delta/Iceberg in Fabric/Databricks) in columnar Parquet.
- **Batch vs streaming:** choose by the latency the business actually needs. "Daily report" doesn't need Flink.

## Architect's lens

- **Start serverless:** Athena or Fabric SQL endpoints over Parquet in the lake are cheap to start and scale later to a warehouse if concurrency demands it.
- Partition data by query patterns (date, region) and compress it; Athena charges per TB scanned.
- Kinesis shards vs Event Hubs throughput/processing units decide ingestion capacity; both have on-demand/auto-inflate modes.
- **Exam trap:** "query data in S3 using SQL without managing infrastructure" → Athena. "Load streaming data into S3/Redshift with no code" → Data Firehose.

## Hands-on lab

1. AWS: query a public dataset with Athena. In the Athena console, set a query result location in S3, then create a table over your own CSV:
   ```sql
   CREATE EXTERNAL TABLE sales (order_id string, region string, amount double, order_date date)
   ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
   LOCATION 's3://<BUCKET>/sales/' TBLPROPERTIES ('skip.header.line.count'='1');
   SELECT region, round(sum(amount),2) AS revenue FROM sales GROUP BY region ORDER BY revenue DESC;
   ```
2. Convert the table to Parquet with a CTAS query and compare "data scanned" for the same query:
   ```sql
   CREATE TABLE sales_parquet WITH (format='PARQUET', external_location='s3://<BUCKET>/sales-parquet/') AS SELECT * FROM sales;
   ```
3. Azure: start a Microsoft Fabric trial (or use an existing workspace), create a Lakehouse, upload the same CSV, and query it from the SQL analytics endpoint.
4. Cleanup: drop the tables and delete the S3 data; end or pause the Fabric trial capacity.

## Check yourself

```quiz
? A team wants to run SQL queries on log files in S3 occasionally, with no servers to manage and pay per query. Which service?
* Amazon Athena
- Amazon Redshift provisioned
- Amazon EMR
- Amazon RDS
> Athena is serverless and charges per data scanned.

? IoT devices send millions of events per second to Azure for real-time processing with Kafka clients. Which ingestion service?
- Azure Service Bus
* Azure Event Hubs
- Azure Queue Storage
- Azure Data Factory
> Event Hubs is the big-data streaming platform and exposes a Kafka endpoint.

? How do you reduce Athena cost for queries that filter by date?
- Use larger S3 objects only
* Store data as compressed Parquet partitioned by date
- Use S3 Glacier
- Increase the Athena workgroup limit
> Columnar formats and partitioning cut the amount of data scanned per query.
```

## Go deeper

- [Analytics on AWS (decision guide)](https://docs.aws.amazon.com/decision-guides/latest/analytics-on-aws-how-to-choose/analytics-on-aws-how-to-choose.html)
- [What is Microsoft Fabric?](https://learn.microsoft.com/fabric/fundamentals/microsoft-fabric-overview)
- [Azure Data Factory](https://learn.microsoft.com/azure/data-factory/introduction)

---
day: 30
title: Database high availability, DR and migration
summary: Multi-AZ, replicas, backups and global databases versus zone redundancy, geo-replication and failover groups, plus DMS.
time: 2.5 h
aws: [RDS Multi-AZ, Aurora Global Database, AWS Backup, DMS, Schema Conversion]
azure: [Zone-redundant SQL, Active geo-replication, Failover groups, Azure Backup, Azure Database Migration Service]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Databases dominate RTO and RPO. AZ-305's business continuity domain asks for HA and backup solutions for relational and non-relational data; SAA-C03 asks which RDS/Aurora feature meets a given recovery target.

## Key concepts

| Goal | AWS | Azure |
|---|---|---|
| Survive an AZ failure automatically | RDS **Multi-AZ** (instance: synchronous standby; cluster: 2 readable standbys) / Aurora replicas in other AZs | **Zone-redundant** configuration (SQL Database, Flexible Server HA zone-redundant) |
| Point-in-time restore | Automated backups (up to 35 days) | Automated backups with PITR (1–35 days), long-term retention (up to 10 years) |
| Cross-region DR for reads and failover | Cross-region read replicas; **Aurora Global Database** (typical lag < 1 s, managed switchover/failover) | **Active geo-replication** (up to 4 readable secondaries); **failover groups** (group of DBs, listener endpoints that follow failover) |
| Centralised backup policy | AWS Backup (cross-account, cross-region copies, vault lock) | Azure Backup / Backup vaults, Backup center |
| NoSQL multi-region | DynamoDB global tables | Cosmos DB multi-region (writes) with service-managed failover |
| Migration | **DMS** (full load + CDC), **DMS Schema Conversion** for heterogeneous engines | **Azure Database Migration Service**, Azure SQL migration extension, native log shipping/LRS for SQL MI |

- **RPO** = how much data you can lose (synchronous replication → ~0; asynchronous → seconds/minutes; backups → hours). **RTO** = how long to recover.
- **Failover groups** give apps stable read-write and read-only listener endpoints, so connection strings don't change after failover.

## Architect's lens

- Multi-AZ is for HA, **not** for scaling reads (classic Multi-AZ instance standbys aren't readable) and **not** for DR across regions.
- Test restores. A backup that's never been restored is a hope, not a plan. Automate a monthly restore drill.
- **Homogeneous** migrations (SQL Server → SQL MI, PostgreSQL → PostgreSQL) are low-risk with native tools; **heterogeneous** (Oracle → PostgreSQL) needs schema/code conversion and much more testing.
- **Exam trap:** "RPO of seconds and RTO under a minute across regions for MySQL/PostgreSQL" → Aurora Global Database. "Group of Azure SQL databases fail over together with same connection string" → failover group.

## Hands-on lab

1. Azure: add a geo-secondary and a failover group to yesterday's or a new SQL database:
   ```bash
   az sql server create -g rg-day26 -n sql-day30-dr-$RANDOM -l australiasoutheast --enable-ad-only-auth \
     --external-admin-principal-type User --external-admin-name $ME --external-admin-sid $MEID
   az sql failover-group create -g rg-day26 -s <PRIMARY_SERVER> --partner-server <DR_SERVER> -n fg-day30 \
     --add-db appdb --failover-policy Automatic --grace-period 1
   az sql failover-group set-primary -g rg-day26 -s <DR_SERVER> -n fg-day30
   ```
   Note the listener name `fg-day30.database.windows.net` stays the same after the switch.
2. AWS: read the DMS docs and sketch a migration of an on-prem SQL Server to Aurora PostgreSQL: source endpoint, replication instance (or DMS Serverless), schema conversion, full load + CDC, cut-over.
3. Write RPO/RTO for: RDS Single-AZ with daily snapshots; RDS Multi-AZ; Aurora Global Database; Azure SQL with failover group.
4. Cleanup: delete the failover group and both servers (`az group delete -n rg-day26 --yes`).

## Module review

Decision drill: for each of these, pick a database on each cloud and justify it in two lines: a banking ledger; a shopping cart; product search; IoT telemetry; a CMS for a news site.

## Check yourself

```quiz
? Classic RDS Multi-AZ (instance deployment) protects against what?
* An AZ or instance failure, with automatic failover to a synchronous standby
- Regional outages
- Read-heavy workloads
- Accidental table drops
> The standby is synchronous and in another AZ; it isn't readable and doesn't protect against logical errors.

? Ten Azure SQL databases must fail over to another region together, and apps must not change connection strings. What do you configure?
- Active geo-replication per database
* A failover group with its listener endpoints
- Long-term backup retention
- Zone redundancy
> Failover groups fail over a set of databases together and provide stable listener DNS names.

? An Oracle database must move to Aurora PostgreSQL with minimal downtime. Which AWS approach?
- Native Oracle Data Guard to Aurora
* DMS Schema Conversion for schema and code, then DMS full load plus change data capture
- Export to S3 and import with Athena
- AWS Backup restore
> Heterogeneous migrations need schema conversion, and CDC keeps the target in sync until cut-over.
```

## Go deeper

- [RDS Multi-AZ deployments](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html)
- [Azure SQL failover groups](https://learn.microsoft.com/azure/azure-sql/database/failover-group-sql-db)
- [AWS Database Migration Service](https://docs.aws.amazon.com/dms/latest/userguide/Welcome.html)
