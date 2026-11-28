---
id: saa-c03
code: SAA-C03
title: AWS Solutions Architect – Associate practice exam
summary: A full-length mock with 65 scenario questions in the real exam's domain mix. 130 minutes, about 72% to pass.
minutes: 130
pass: 72
after_day: 35
vendor: aws
domains:
  secure: Design secure architectures
  resilient: Design resilient architectures
  performance: Design high-performing architectures
  cost: Design cost-optimized architectures
---

@secure
? A company stores contracts in Amazon S3. Security requires that objects are encrypted at rest with keys the company controls, and that every use of a key is logged. Which option meets the requirements with the least operational overhead?
- SSE-S3 with default bucket encryption
* SSE-KMS with a customer managed key, with key usage recorded by AWS CloudTrail
- SSE-C, with the application sending its own key on every request
- Client-side encryption with keys stored on an on-premises HSM
> A customer managed KMS key gives the company control of the key policy and rotation, and CloudTrail logs every KMS API call. SSE-C and client-side encryption add key-handling work.

? An application on Amazon EC2 reads from a DynamoDB table. Access keys are currently stored in a configuration file on the instance. What is the MOST secure fix?
- Move the access keys to environment variables
- Encrypt the configuration file with KMS
* Attach an IAM role to the instance through an instance profile and remove the keys
- Store the keys in the instance user data
> Instance profiles deliver temporary, automatically rotated credentials. No long-lived keys remain on the instance.

? A partner company in another AWS account needs read-only access to objects under the reports/ prefix of one S3 bucket. What is the most secure approach with the least overhead?
- Create an IAM user for the partner and share its access keys
- Make the reports/ prefix public with a bucket policy
* Add a bucket policy that allows the partner account's IAM role s3:GetObject on the reports/ prefix, and have the partner allow that action in their own IAM policy
- Copy the objects to a bucket in the partner's account every night
> Cross-account access needs both sides to agree: the resource policy grants it, and the caller's identity policy allows it. No credentials are shared.

? A company uses AWS Organizations. Member accounts must never be able to stop or delete AWS CloudTrail trails, even with administrator access. What should the solutions architect do?
- Create an IAM policy denying the actions and attach it to every user
* Attach a service control policy that denies cloudtrail:StopLogging and cloudtrail:DeleteTrail to the organizational units
- Enable AWS Config rules that detect stopped trails
- Turn on CloudTrail log file validation
> SCPs set the maximum permissions for every principal in member accounts, including administrators. Config only detects; validation only proves integrity.

? A public web application behind an Application Load Balancer receives SQL injection attempts and request floods from a small set of IP addresses. Which solution addresses both?
- Network ACL rules that block the IP addresses
* AWS WAF on the ALB with the managed SQL injection rule group and a rate-based rule
- AWS Shield Standard
- Amazon GuardDuty with automatic remediation
> WAF inspects HTTP requests: managed rules block SQL injection and rate-based rules throttle floods. NACLs can't inspect requests and IPs change.

? EC2 instances in a private subnet must upload data to Amazon S3. The traffic must not traverse the internet and cost must be minimal. What should the architect do?
- Add a NAT gateway and route 0.0.0.0/0 to it
* Create an S3 gateway VPC endpoint and add it to the private subnet's route table
- Create an S3 interface endpoint in each Availability Zone
- Give the instances public IP addresses and use S3 Transfer Acceleration
> Gateway endpoints for S3 are free and keep traffic on the AWS network. Interface endpoints work too but cost per hour and per GB.

? A company's Amazon RDS for PostgreSQL credentials must be rotated automatically every 30 days without application downtime. What should the architect recommend?
* Store the credentials in AWS Secrets Manager with automatic rotation and have the application retrieve them at runtime
- Store the credentials in an encrypted S3 object and replace it monthly
- Store the credentials as a SecureString in Systems Manager Parameter Store
- Hard-code the credentials and redeploy monthly
> Secrets Manager has native rotation for RDS. Parameter Store doesn't rotate secrets by itself.

? A new AWS account has been created. Which TWO actions best protect the root user? (Choose two.)
* Enable MFA on the root user
* Delete any root user access keys
- Share the root password with two administrators for emergencies
- Use the root user for day-to-day billing tasks
- Create root access keys for use with the AWS CLI
> Root has unrestricted access. Protect it with MFA, keep no access keys, and use it only for the few tasks that require it.

? A three-tier application uses an Auto Scaling group for the application tier. The database must accept connections only from application instances, whose IP addresses change. What should the architect configure?
- A network ACL on the database subnet allowing the application subnet CIDR
* An inbound rule on the database security group that references the application tier's security group
- An inbound rule allowing 0.0.0.0/0 on the database port
- A VPC endpoint for the database
> Security groups can reference other security groups, so membership, not IP addresses, decides access.

? The security team wants to be alerted when an EC2 instance communicates with known command-and-control servers. Which service should be enabled?
* Amazon GuardDuty
- Amazon Inspector
- AWS Config
- Amazon Macie
> GuardDuty analyses VPC Flow Logs, DNS logs and CloudTrail for active threats. Inspector finds vulnerabilities; Macie finds sensitive data in S3.

? Developers in a sandbox account must be able to create IAM roles for their Lambda functions without being able to grant more permissions than a defined set. What should the architect use?
- An SCP that denies iam:CreateRole
* A permissions boundary, with a policy condition that requires every role they create to carry it
- AWS Config rules that delete over-privileged roles
- A resource-based policy on each Lambda function
> Permissions boundaries cap the maximum permissions of the roles developers create, so they can't escalate privileges.

? A mobile app lets users upload photos directly to Amazon S3. The app must not contain AWS credentials, and each user may write only to their own prefix. What should the architect use?
- An IAM user whose keys are embedded in the app
- A public bucket with random object names
* Amazon Cognito identity pools issuing temporary credentials, with an IAM policy that uses the ${cognito-identity.amazonaws.com:sub} variable in the resource ARN
- Bucket ACLs that grant each user write access
> Identity pools exchange user sign-in for temporary credentials, and the policy variable limits each user to their own prefix.

? A company requires that every new Amazon EBS volume in a Region is encrypted, even if a developer forgets to request it. What should the architect do?
* Turn on EBS encryption by default for the account in that Region
- Create an AWS Config rule that flags unencrypted volumes
- Use only encrypted AMIs
- Add encryption commands to each instance's user data
> Encryption by default is a per-Region account setting that encrypts all new volumes and snapshot copies automatically.

? An S3 bucket must reject any request that is not sent over HTTPS. Which approach meets this requirement?
- Enable S3 Block Public Access
- Enable default encryption with SSE-KMS
* Add a bucket policy that denies all actions when aws:SecureTransport is false
- Enable S3 Transfer Acceleration
> The aws:SecureTransport condition key is false for plain HTTP requests, so an explicit deny forces TLS.

? A company has 2,000 employees in Microsoft Entra ID and 30 AWS accounts in AWS Organizations. Employees need single sign-on to the accounts with permissions managed centrally. What should the architect implement?
- An IAM user in every account for each employee
* IAM Identity Center with Microsoft Entra ID as the external identity provider, using SAML and SCIM provisioning
- AWS Directory Service Simple AD
- Amazon Cognito user pools
> Identity Center federates with Entra ID, syncs users and groups with SCIM, and maps groups to permission sets in each account.

? A Lambda function needs a database password that rarely changes. The team wants the lowest cost and no rotation is required. Where should the password be stored?
- AWS Secrets Manager
* AWS Systems Manager Parameter Store as a SecureString standard parameter
- An environment variable in plain text
- An S3 object with public read access
> Standard SecureString parameters are encrypted with KMS and have no storage charge. Secrets Manager charges per secret, which only pays off when you need rotation.

? Auditors require every API call in all accounts of an organization to be logged to one location where logs can't be altered or deleted. What should the architect do?
- Enable CloudTrail separately in each account with its own bucket
* Create an organization trail that delivers to an S3 bucket in a dedicated log archive account, with S3 Object Lock enabled
- Stream CloudWatch metrics to a central account
- Enable VPC Flow Logs in every VPC
> An organization trail covers all accounts automatically, and Object Lock makes the delivered logs write-once.

? An internet-facing application needs protection from large DDoS attacks, access to the AWS DDoS response team, and protection from scaling charges caused by attacks. Which TWO actions should the architect take? (Choose two.)
* Subscribe to AWS Shield Advanced and protect the CloudFront distribution and ALB
* Serve the application through Amazon CloudFront in front of the ALB
- Replace the ALB with a Network Load Balancer
- Enable Amazon Inspector on all instances
- Add a network ACL that denies all inbound traffic
> Shield Advanced adds advanced detection, response team access and cost protection; CloudFront absorbs attacks at the edge.

? No S3 bucket in an account may ever be made public, even by mistake. What is the most effective control?
- Train developers to avoid public ACLs
* Turn on S3 Block Public Access at the account level
- Enable versioning on all buckets
- Enable default encryption
> Account-level Block Public Access overrides bucket policies and ACLs that would grant public access.

? An ALB must serve HTTPS with a public certificate that renews automatically at no cost. What should the architect use?
- A self-signed certificate imported into IAM
* A public certificate from AWS Certificate Manager attached to the ALB HTTPS listener
- A certificate from a commercial CA renewed manually each year
- TLS termination on each EC2 instance
> ACM public certificates are free when used with integrated services such as ALB and renew automatically.

@resilient
? A web application runs on one EC2 instance. It must keep running if an Availability Zone fails, with automatic recovery. What should the architect do?
- Take hourly EBS snapshots
- Move the instance to a larger instance type
* Run the application in an Auto Scaling group across at least two Availability Zones behind an Application Load Balancer
- Add a second Elastic IP address
> Multi-AZ Auto Scaling replaces failed instances and the ALB routes only to healthy ones.

? A front end sends orders straight to a back-end service. During sales the back end is overloaded and orders are lost. What design change prevents order loss?
- Increase the back-end instance size
* Put an Amazon SQS queue between the tiers and have the back end poll it, scaling on queue depth
- Use Amazon SNS to push orders to the back end
- Put the back end behind a second load balancer
> A queue buffers orders durably and lets the back end process them at its own pace. SNS push still overwhelms a slow consumer.

? An Amazon RDS for MySQL database must fail over automatically with no data loss if an Availability Zone fails. What should the architect configure?
- A read replica in another Availability Zone
* A Multi-AZ deployment
- Automated backups with a 35-day retention period
- A larger DB instance class
> Multi-AZ keeps a synchronous standby in another AZ and fails over automatically. Read replicas are asynchronous.

? A MySQL-compatible database needs an RPO of about 1 second and an RTO of about 1 minute for a regional outage. Which solution meets these targets?
- RDS for MySQL with cross-Region automated backup copies
* Amazon Aurora Global Database with a secondary cluster in another Region
- RDS for MySQL Multi-AZ
- Daily snapshots copied to another Region
> Aurora Global Database replicates storage across Regions with typical lag under a second and supports fast promotion.

? A company is designing a warm standby disaster recovery strategy in a second Region. Which TWO components are part of this strategy? (Choose two.)
* A scaled-down but fully working copy of the production environment running in the second Region
* Amazon Route 53 failover routing with health checks on the primary endpoint
- Weekly backups that are restored only after a disaster
- All resources in a single Availability Zone to save cost
- AMIs copied to the second Region only when a disaster happens
> Warm standby keeps a smaller running copy that scales up, and DNS failover moves traffic. Restoring from weekly backups is backup and restore.

? Users are logged out whenever the Auto Scaling group scales in. How should the architect fix this?
- Disable scale-in
- Enable sticky sessions on the load balancer only
* Store session state in Amazon ElastiCache or DynamoDB instead of on the instances
- Use larger instances
> Externalising session state makes instances disposable. Sticky sessions still lose data when an instance is removed.

? Each new order must be processed independently by billing, shipping and analytics, each with its own retries. What should the architect design?
- One SQS queue read by all three systems
* An SNS topic with three SQS queues subscribed, one per system
- Three Lambda functions polling the same queue
- A Kinesis stream with one shard
> SNS fans out a copy to each queue, and each consumer retries and dead-letters independently.

? Messages must be processed exactly once and in order for each customer, while different customers are processed in parallel. What should the architect use?
- SQS standard queue
* SQS FIFO queue with the customer ID as the message group ID
- SNS standard topic
- Kinesis Data Firehose
> FIFO queues order messages within a message group and deduplicate, while separate groups are processed in parallel.

? A static website is served from Amazon S3 through Amazon CloudFront. It must stay available if the primary Region becomes unavailable. What should the architect do?
- Enable S3 versioning
* Replicate the bucket to a second Region with S3 Cross-Region Replication and configure a CloudFront origin group with failover
- Use S3 One Zone-IA
- Increase the CloudFront cache TTL to one year
> An origin group fails over to the secondary bucket when the primary returns errors; replication keeps the content in sync.

? Instances in private subnets in two Availability Zones use one NAT gateway in AZ A. When AZ A failed, instances in AZ B lost internet access. What fixes this?
- Use a larger NAT gateway
* Deploy a NAT gateway in each Availability Zone and route each private subnet to the NAT gateway in its own AZ
- Replace the NAT gateway with an internet gateway for the private subnets
- Add a second route to the same NAT gateway
> NAT gateways are zonal. One per AZ removes the cross-AZ dependency.

? A Lambda function processes messages from an SQS queue. A few malformed messages fail repeatedly and are retried forever. What should the architect configure?
- A longer visibility timeout
* A dead-letter queue with a redrive policy and a maxReceiveCount
- A larger batch size
- An SNS topic on the queue
> After the set number of receives, messages move to the DLQ where they can be inspected and alarmed on.

? A company uses AWS Direct Connect from its data centre. It needs low-cost backup connectivity in case the Direct Connect link fails. What should the architect recommend?
- A second Direct Connect connection at the same location
* An AWS Site-to-Site VPN over the internet as a backup path
- VPC peering
- AWS Global Accelerator
> VPN is quick and cheap to set up and is the classic backup for a private circuit. A second DX link costs more.

? A DynamoDB table must support low-latency reads and writes from users in two Regions, active in both. What should the architect use?
- DynamoDB Accelerator in each Region
* DynamoDB global tables with replicas in both Regions
- Cross-Region read replicas
- Daily DynamoDB exports to S3 in the other Region
> Global tables replicate data across Regions and accept writes in every replica.

? Users sometimes overwrite or delete important S3 objects by mistake. The company must be able to restore earlier versions. What should the architect enable?
* S3 Versioning on the bucket
- S3 Transfer Acceleration
- S3 Intelligent-Tiering
- Server access logging
> Versioning keeps every version, so overwritten or deleted objects can be restored.

? The application process on an EC2 instance crashes, but the instance stays running and the Auto Scaling group doesn't replace it. What should the architect change?
- Add a CloudWatch alarm on CPU utilisation
* Configure the Auto Scaling group to use Elastic Load Balancing health checks
- Increase the health check grace period to one hour
- Use a larger instance type
> EC2 status checks only look at the instance. ELB health checks test the application and trigger replacement.

? A company needs one policy that backs up EBS volumes, RDS databases and EFS file systems across accounts, with copies in another Region. What should the architect use?
- Lambda functions that create snapshots on a schedule
* AWS Backup with a backup plan that includes a cross-Region copy rule
- Amazon Data Lifecycle Manager only
- S3 replication
> AWS Backup centralises policies across services and accounts, and copy rules send backups to another Region.

? An application needs 6 instances at peak and must keep full capacity during the loss of one Availability Zone without having to scale during the event. Which deployment meets this?
- 6 instances, 2 in each of 3 Availability Zones
* 9 instances, 3 in each of 3 Availability Zones
- 8 instances, 4 in each of 2 Availability Zones
- 6 instances in one Availability Zone with a warm pool
> Losing one of three AZs leaves 6 instances. Two AZs with 4 each leaves only 4. This is static stability.

@performance
? Users worldwide load a web application with both static and dynamic content from an origin in one Region. Pages are slow for distant users. What should the architect do?
* Put Amazon CloudFront in front of the origin
- Move the origin to a larger instance type
- Use S3 Transfer Acceleration
- Add read replicas to the database
> CloudFront caches static content at the edge and speeds up dynamic requests over the AWS backbone.

? A multiplayer game uses UDP and needs two static IP addresses that route players to the nearest healthy Regional endpoint with fast failover. What should the architect use?
- Amazon CloudFront
- Route 53 latency-based routing
* AWS Global Accelerator
- Application Load Balancer
> Global Accelerator provides static anycast IPs for TCP and UDP and fails over quickly without DNS caching delays.

? A read-heavy application runs the same expensive queries against Amazon RDS thousands of times per minute. Which change reduces latency with minimal code changes?
- Enable Multi-AZ
* Add an Amazon ElastiCache cache using the cache-aside pattern
- Increase allocated storage
- Move to Amazon S3
> Caching repeated query results removes most of the database load and returns results from memory.

? A DynamoDB-backed leaderboard needs microsecond read latency for hot items. What should the architect add?
* DynamoDB Accelerator (DAX)
- A global secondary index
- DynamoDB Streams
- Amazon S3 caching
> DAX is an in-memory cache for DynamoDB that returns reads in microseconds.

? Dozens of Linux EC2 instances across Availability Zones need a shared POSIX file system that grows automatically. What should the architect use?
- Amazon EBS Multi-Attach
* Amazon EFS
- Instance store volumes
- Amazon FSx for Windows File Server
> EFS is a Regional NFS file system mounted by many instances at once and scales automatically.

? A tightly coupled HPC application needs the lowest possible network latency between its instances. What should the architect use?
- A spread placement group
* A cluster placement group with Elastic Fabric Adapter–capable instances
- Instances spread across three Regions
- A partition placement group across AZs
> Cluster placement groups place instances close together in one AZ, and EFA gives low-latency, high-throughput networking.

? A database on EC2 needs 150,000 IOPS with sub-millisecond latency on a single volume. Which EBS volume type meets this?
- gp3
* io2 Block Express
- st1
- sc1
> io2 Block Express supports up to 256,000 IOPS per volume with sub-millisecond latency. Throughput-optimised HDD types don't suit random IOPS.

? Users around the world upload video files of about 5 GB to one S3 bucket and uploads are slow. Which TWO actions improve upload performance? (Choose two.)
* Enable S3 Transfer Acceleration on the bucket
* Use multipart upload in the client
- Change the storage class to S3 One Zone-IA
- Use CloudFront signed cookies
- Enable S3 Versioning
> Transfer Acceleration routes uploads through edge locations, and multipart upload sends parts in parallel and retries only failed parts.

? Analysts query CSV log files in S3 with Amazon Athena. Queries are slow and cost too much. What improves both?
- Move the data to S3 Glacier
* Convert the data to compressed Apache Parquet partitioned by date
- Increase the Athena query timeout
- Copy the data to Amazon RDS
> Athena charges per data scanned. Columnar, compressed and partitioned data scans far less.

? Clickstream events must be ingested in real time, read by three independent applications, and replayable for seven days. What should the architect use?
- Amazon SQS standard queue
- Amazon SNS
* Amazon Kinesis Data Streams
- Amazon Data Firehose to S3 only
> Kinesis Data Streams retains ordered records and lets multiple consumers read independently and replay.

? A serverless API has a predictable spike every weekday at 9:00 and must keep latency consistently low during it. What should the architect configure for the Lambda functions?
- A larger memory size only
* Provisioned concurrency, scaled up on a schedule before 9:00
- Reserved concurrency of 0
- A longer timeout
> Provisioned concurrency keeps execution environments initialised, so the spike avoids cold starts.

? Lambda functions in a VPC open new connections to an Amazon RDS database, which runs out of connections during traffic spikes. What should the architect do?
* Put Amazon RDS Proxy between the functions and the database
- Increase the Lambda timeout
- Move the functions out of the VPC
- Enable Multi-AZ on the database
> RDS Proxy pools and shares connections across many concurrent function invocations.

? An in-memory analytics engine running on EC2 needs a large amount of RAM relative to vCPUs. Which instance family fits best?
- C family (compute optimised)
* R family (memory optimised)
- T family (burstable)
- I family (storage optimised)
> Memory-optimised R instances provide a high memory-to-vCPU ratio for in-memory workloads.

? A team wants to run containerised microservices without managing servers or clusters of EC2 instances. What should the architect choose?
- Amazon EKS with self-managed node groups
* Amazon ECS on AWS Fargate
- EC2 instances with Docker installed
- AWS Batch on EC2
> Fargate runs containers without servers to provision, patch or scale.

? Reporting queries slow down the writer instance of an Amazon Aurora cluster. What should the architect do?
- Increase the storage size
* Add Aurora Replicas and point reporting at the cluster's reader endpoint
- Enable Aurora Backtrack
- Move reporting to the writer endpoint during off-peak hours only
> Aurora Replicas share the cluster storage and serve reads, and the reader endpoint load-balances across them.

? Several microservices sit behind one load balancer. Requests to /api/orders and /api/users must go to different target groups. Which load balancer should the architect use?
* Application Load Balancer with path-based routing rules
- Network Load Balancer
- Gateway Load Balancer
- Classic Load Balancer
> ALB routes HTTP requests by path, host and headers to different target groups.

@cost
? A company runs a steady workload 24/7 for three years. It may change instance families and move part of it to AWS Fargate. Which purchase option saves the most while keeping that flexibility?
- Standard Reserved Instances for the current instance family
* Compute Savings Plans
- Spot Instances
- On-Demand Capacity Reservations
> Compute Savings Plans apply across instance families, Regions, Fargate and Lambda.

? A nightly batch job can be interrupted and restarted from checkpoints. Which EC2 purchasing option is most cost-effective?
- Reserved Instances
- On-Demand Instances
* Spot Instances
- Dedicated Hosts
> Spot offers large discounts for interruptible, fault-tolerant work.

? Application logs are read often for 30 days, almost never afterwards, and must be kept for 7 years. Which S3 configuration is most cost-effective?
- Keep everything in S3 Standard for 7 years
* S3 Standard, with a lifecycle rule that moves objects to S3 Glacier Deep Archive after 30 days and expires them after 7 years
- S3 Intelligent-Tiering with no expiration
- S3 One Zone-IA from day one
> Lifecycle rules move data to the cheapest archive tier once access stops, and expiration deletes it after the retention period.

? A 500 TB dataset has unknown and changing access patterns. The company wants to minimise storage cost without managing lifecycle rules. Which storage class should be used?
* S3 Intelligent-Tiering
- S3 Standard
- S3 Glacier Deep Archive
- S3 One Zone-IA
> Intelligent-Tiering moves objects between access tiers automatically based on actual use.

? Development EC2 instances are used only 08:00–18:00 on weekdays. What saves the most cost?
- Buy 3-year Reserved Instances
* Stop the instances outside business hours with a schedule, for example AWS Instance Scheduler
- Move them to larger instances
- Use Dedicated Instances
> Running 50 of 168 hours a week cuts compute cost by about 70%. Commitments would pay for idle hours.

? A company's NAT gateway data processing charges are high because private instances download large files from S3 in the same Region. What reduces cost?
* Add an S3 gateway VPC endpoint to the private route tables
- Add a second NAT gateway
- Use S3 Transfer Acceleration
- Move the instances to public subnets with Elastic IPs
> Gateway endpoints carry S3 traffic at no charge, bypassing the NAT gateway.

? A media company serves large video files directly from EC2 to internet users, and data transfer out costs are high. What should the architect do?
- Move the files to EBS io2 volumes
* Serve the files through Amazon CloudFront with the EC2 or S3 origin
- Use larger EC2 instances
- Enable S3 Transfer Acceleration for downloads
> CloudFront caches files at the edge, transfer from AWS origins to CloudFront is free, and its delivery rates are lower than direct transfer out.

? A company wants recommendations for over-provisioned EC2 instances based on actual utilisation. Which service should it use?
- AWS Budgets
* AWS Compute Optimizer
- AWS Cost and Usage Report
- Amazon Inspector
> Compute Optimizer analyses utilisation metrics and recommends better instance types and sizes.

? Medical images are accessed about once a quarter, but when requested they must be returned in milliseconds. Which storage class is most cost-effective?
- S3 Standard
* S3 Glacier Instant Retrieval
- S3 Glacier Flexible Retrieval
- S3 Glacier Deep Archive
> Glacier Instant Retrieval suits rarely accessed data that still needs millisecond access, at lower storage cost than Standard-IA.

? A production RDS database runs 24/7 for the next three years, and a development database is used a few hours a week. Which TWO actions reduce cost with the least impact? (Choose two.)
* Buy Reserved DB Instances for the production database
* Move the development database to Aurora Serverless v2 with a low minimum capacity
- Enable Multi-AZ on the development database
- Switch the development database to Provisioned IOPS storage
- Increase backup retention to 35 days for both
> Reservations discount steady workloads; serverless capacity scales down when the development database is idle.

? Finance needs to see monthly AWS cost per project across several accounts. Resources are already tagged with project. What must the architect do?
* Activate project as a cost allocation tag in the management account and group by it in Cost Explorer
- Create a separate AWS Organization per project
- Enable AWS Config
- Export CloudTrail logs to Athena
> Tags appear in billing data only after they're activated as cost allocation tags.

? A workload needs 3 instances around the clock and 10 instances for about two hours each day. Which purchasing mix is most cost-effective?
- 10 Reserved Instances
* A Savings Plan covering the 3 always-on instances, with On-Demand (or Spot, if interruption is acceptable) for the daily peak
- 10 On-Demand Instances running all day
- Dedicated Hosts for all instances
> Commit only to the steady baseline and pay as you go for the short daily peak.
