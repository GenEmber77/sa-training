---
day: 21
title: Object storage - S3 and Blob Storage
summary: Storage classes and access tiers, lifecycle rules, versioning, replication, immutability and redundancy options.
time: 2.5 h
aws: [S3, S3 Intelligent-Tiering, S3 Glacier, Object Lock, Replication]
azure: [Blob Storage, Access tiers, Lifecycle management, Immutable storage, Object replication]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

Object storage is the cheapest, most durable place for data and the backbone of data lakes, backups, static sites and media. Choosing tiers and lifecycle rules well is one of the easiest cost wins an architect can make.

## Key concepts

| AWS S3 storage class | Azure Blob equivalent | Use for | Watch out |
|---|---|---|---|
| S3 Standard | Hot tier | Frequently accessed data | Highest storage price |
| S3 Intelligent-Tiering | Lifecycle rules based on last access time | Unknown or changing access | Small monitoring fee per object |
| S3 Standard-IA / One Zone-IA | Cool tier | Accessed monthly-ish | Minimum duration and retrieval fees |
| S3 Glacier Instant Retrieval | Cold tier | Quarterly access, millisecond reads | 90-day minimum |
| S3 Glacier Flexible Retrieval / Deep Archive | Archive tier | Compliance archives | Hours to rehydrate; 90/180-day minimums |

- **Durability vs availability:** S3 is designed for 11 nines of durability across ≥3 AZs (except One Zone classes). Azure durability depends on your **redundancy** choice:
  - **LRS** (3 copies, one data centre), **ZRS** (3 zones), **GRS / RA-GRS** (LRS + async copy to the paired region), **GZRS / RA-GZRS** (ZRS + async geo copy). "RA-" means you can read the secondary.
- **Versioning + lifecycle:** keep old versions, then expire or tier them. Lifecycle rules move objects between classes/tiers by age or last access.
- **Immutability (WORM):** S3 **Object Lock** (governance or compliance mode, legal holds) ↔ Azure **immutable blob storage** (time-based retention and legal holds at container or version level). Ransomware protection and SEC/FINRA-style retention questions point here.
- **Replication:** S3 Cross-Region and Same-Region Replication (with Replication Time Control for a 15-minute SLA) ↔ Azure **object replication** between accounts, or GRS at the account level.
- **Performance:** S3 scales per prefix (thousands of requests per second per prefix); use multipart upload for large files and Transfer Acceleration for distant uploaders. Azure: premium block blob accounts for low latency; hierarchical namespace (ADLS Gen2) for analytics.

## Architect's lens

- Storage cost is often dominated by **requests and egress**, not GB stored. Put a CDN in front of hot public content.
- Small objects and archive tiers don't mix: per-object overheads and minimum billable sizes can make archiving millions of tiny files more expensive.
- **Exam trap:** "data accessed unpredictably, minimise cost without operational overhead" → S3 Intelligent-Tiering. "Must be retrievable within milliseconds but accessed once a quarter" → Glacier Instant Retrieval / Cold tier.

## Hands-on lab

1. AWS: versioned bucket with a lifecycle rule:
   ```bash
   B=day21-$RANDOM-$(date +%s)
   aws s3api create-bucket --bucket $B --create-bucket-configuration LocationConstraint=ap-southeast-2
   aws s3api put-bucket-versioning --bucket $B --versioning-configuration Status=Enabled
   cat > lc.json <<'EOF'
   {"Rules":[{"ID":"tier-and-expire","Status":"Enabled","Filter":{"Prefix":"logs/"},
     "Transitions":[{"Days":30,"StorageClass":"STANDARD_IA"},{"Days":90,"StorageClass":"GLACIER_IR"}],
     "NoncurrentVersionExpiration":{"NoncurrentDays":30},"Expiration":{"Days":365}}]}
   EOF
   aws s3api put-bucket-lifecycle-configuration --bucket $B --lifecycle-configuration file://lc.json
   echo v1 > a.txt && aws s3 cp a.txt s3://$B/logs/a.txt && echo v2 > a.txt && aws s3 cp a.txt s3://$B/logs/a.txt
   aws s3api list-object-versions --bucket $B --prefix logs/a.txt --query "Versions[].VersionId"
   ```
2. Azure: ZRS account with a lifecycle policy:
   ```bash
   az group create -n rg-day21 -l australiaeast
   az storage account create -g rg-day21 -n stday21$RANDOM --sku Standard_ZRS --kind StorageV2 --allow-blob-public-access false
   cat > policy.json <<'EOF'
   {"rules":[{"enabled":true,"name":"tier-logs","type":"Lifecycle","definition":{
     "filters":{"blobTypes":["blockBlob"],"prefixMatch":["logs/"]},
     "actions":{"baseBlob":{"tierToCool":{"daysAfterModificationGreaterThan":30},
                            "tierToArchive":{"daysAfterModificationGreaterThan":180},
                            "delete":{"daysAfterModificationGreaterThan":365}}}}}]}
   EOF
   az storage account management-policy create -g rg-day21 --account-name <ACCOUNT> --policy @policy.json
   ```
3. Cleanup: empty and delete the bucket (`aws s3 rb s3://$B --force` won't remove old versions, so delete versions first or use the console's **Empty**); `az group delete -n rg-day21 --yes`.

## Check yourself

```quiz
? Which Azure redundancy option survives a zone outage and a regional outage, and lets you read from the secondary region?
- LRS
- ZRS
- GRS
* RA-GZRS
> GZRS replicates across zones in the primary and asynchronously to the secondary; RA- adds read access there.

? Regulations require that backup files can't be deleted or overwritten by anyone, including administrators, for 7 years. Which S3 feature?
- Versioning only
- A bucket policy denying DeleteObject
* Object Lock in compliance mode with a 7-year retention period
- S3 Glacier Deep Archive
> Compliance mode can't be shortened or removed by any user, including root, until retention expires.

? Access patterns for a 500 TB dataset are unknown and change over time. What minimises cost with no manual effort?
* S3 Intelligent-Tiering
- S3 Standard with manual moves
- S3 One Zone-IA
- S3 Glacier Deep Archive
> Intelligent-Tiering moves objects between access tiers automatically based on usage.
```

## Go deeper

- [S3 storage classes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html)
- [Azure Blob access tiers](https://learn.microsoft.com/azure/storage/blobs/access-tiers-overview)
- [Azure Storage redundancy](https://learn.microsoft.com/azure/storage/common/storage-redundancy)

---
day: 22
title: Block and file storage
summary: EBS, EFS and FSx versus Managed Disks, Azure Files and Azure NetApp Files, plus snapshots and performance.
time: 2 h
aws: [EBS, EFS, FSx for Windows, FSx for NetApp ONTAP, FSx for Lustre]
azure: [Managed Disks, Azure Files, Azure NetApp Files, Elastic SAN, Azure Managed Lustre]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

Databases on VMs, lift-and-shift file servers and HPC clusters all depend on block and file storage. The wrong volume type is a common cause of "the cloud is slow".

## Key concepts

| Need | AWS | Azure |
|---|---|---|
| Boot/data disk for one VM | EBS: gp3 (default), io2 Block Express (high IOPS), st1/sc1 (throughput HDD) | Managed Disks: Standard HDD/SSD, Premium SSD, Premium SSD v2, Ultra Disk |
| Shared disk for clusters | EBS Multi-Attach (io1/io2) | Shared disks (Premium/Ultra) |
| Very fast temporary disk | Instance store | Temporary/local NVMe disk |
| Linux NFS file share | EFS (regional, elastic) | Azure Files NFS (premium), Azure NetApp Files |
| Windows SMB file share | FSx for Windows File Server | Azure Files SMB (with Entra/AD auth) |
| Enterprise NAS features | FSx for NetApp ONTAP | Azure NetApp Files |
| HPC scratch | FSx for Lustre | Azure Managed Lustre |
| Block storage SAN | — | Azure Elastic SAN |

- **EBS is zonal:** a volume lives in one AZ and attaches to instances there. Snapshots are regional (stored in S3) and can be copied across regions.
- **gp3** lets you set IOPS and throughput independently of size; it is cheaper than gp2 and the right default.
- **Premium SSD v2** (Azure) similarly decouples IOPS/throughput from size, at a lower price than Premium SSD for many workloads.
- **Azure Files** tiers: Premium (SSD) and standard (transaction optimised, hot, cool). **Azure File Sync** caches shares on Windows servers on-premises.

## Architect's lens

- Size disks for **IOPS and throughput**, not just capacity, and check the **VM's own limits** (an instance or VM size caps total disk throughput).
- Use **snapshots + AWS Backup / Azure Backup** policies, not hand-made snapshots.
- Choose EFS/Azure Files when many instances must share files; otherwise prefer object storage, which is cheaper and scales further.
- **Exam trap:** "Windows file shares with AD integration, fully managed" → FSx for Windows File Server / Azure Files with AD DS or Entra Kerberos.

## Hands-on lab

1. AWS: create a gp3 volume with custom IOPS and snapshot it:
   ```bash
   VOL=$(aws ec2 create-volume --availability-zone ap-southeast-2a --size 20 --volume-type gp3 --iops 4000 --throughput 250 \
     --tag-specifications 'ResourceType=volume,Tags=[{Key=lab,Value=day22}]' --query VolumeId --output text)
   aws ec2 create-snapshot --volume-id $VOL --description day22
   ```
2. Azure: create an Azure Files share and mount it from Cloud Shell or a VM:
   ```bash
   az group create -n rg-day22 -l australiaeast
   az storage account create -g rg-day22 -n stday22$RANDOM --sku Standard_LRS --kind StorageV2
   az storage share-rm create -g rg-day22 --storage-account <ACCOUNT> -n team --quota 100
   ```
   In the portal, open the share → **Connect** to get the mount script for Linux or Windows.
3. Reading task: compare EFS throughput modes (Elastic, Provisioned, Bursting) with Azure Files premium provisioning.
4. Cleanup: delete the snapshot and volume; `az group delete -n rg-day22 --yes`.

## Check yourself

```quiz
? An EBS volume must be attached to an instance in a different AZ. What do you do?
- Detach and attach it directly
* Snapshot it and create a new volume from the snapshot in the target AZ
- Enable Multi-Attach
- Move it with DataSync
> EBS volumes are zonal; snapshots let you recreate them in another AZ or region.

? Many Linux instances across AZs need a shared, elastic POSIX file system. Which AWS service?
* Amazon EFS
- EBS gp3
- Instance store
- FSx for Windows File Server
> EFS is a regional NFS file system that many instances can mount concurrently.

? A database VM needs high IOPS but only 200 GB of capacity, at the lowest cost on Azure. Which disk type is usually best?
- Standard HDD
* Premium SSD v2 with provisioned IOPS
- Standard SSD at 4 TB to get more IOPS
- Azure Files
> Premium SSD v2 lets you provision IOPS and throughput independently of size.
```

## Go deeper

- [EBS volume types](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volume-types.html)
- [Azure managed disk types](https://learn.microsoft.com/azure/virtual-machines/disks-types)
- [Azure Files planning](https://learn.microsoft.com/azure/storage/files/storage-files-planning)

---
day: 23
title: Securing and sharing storage
summary: Bucket policies, Block Public Access and presigned URLs versus SAS tokens, storage firewalls and private endpoints.
time: 2 h
aws: [S3 Block Public Access, Bucket policies, Presigned URLs, Access Points, SSE-KMS]
azure: [SAS tokens, Storage firewall, Private endpoints, Entra ID data roles, Customer-managed keys]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

Public buckets are the classic cloud breach headline. Architects design storage access so the safe path is the easy path: private by default, short-lived links for sharing, identity-based access for apps.

## Key concepts

| Control | AWS S3 | Azure Storage |
|---|---|---|
| Account-wide "no public access" | S3 Block Public Access (on by default for new buckets), Object Ownership "bucket owner enforced" (ACLs off) | `allowBlobPublicAccess=false` (default for new accounts) |
| Identity-based access for apps | IAM roles + bucket policy | Entra ID + data roles (Storage Blob Data Reader/Contributor) |
| Time-limited link | Presigned URL (signed with the caller's credentials) | SAS token: **user delegation SAS** (signed with Entra credentials, preferred), service SAS, account SAS |
| Network restriction | Bucket policy `aws:SourceVpce` / `aws:SourceVpc`, VPC endpoints | Storage firewall (selected networks), private endpoints, disable public network access |
| Encryption at rest | SSE-S3 (default), SSE-KMS, DSSE-KMS, SSE-C | Microsoft-managed keys (default), customer-managed keys in Key Vault, infrastructure double encryption |
| Shared datasets for many teams | S3 Access Points / Access Grants | Separate containers + RBAC at container scope |

- **Shared Key (account key) access** in Azure is effectively root for the account. Disable it (`allowSharedKeyAccess=false`) where apps can use Entra ID.
- **CORS** settings are needed when browsers upload directly to S3 or Blob with signed URLs.

## Architect's lens

- **Direct-to-storage uploads:** browser asks your API for a presigned URL or user delegation SAS → uploads directly to storage → storage event triggers processing. Your servers never carry the bytes.
- Use **SSE-KMS with S3 Bucket Keys** to cut KMS request costs on busy buckets.
- **Exam trap:** "give a partner temporary download access to one file" → presigned URL / SAS with short expiry, not a public bucket and not an IAM user.

## Hands-on lab

1. AWS: generate a presigned URL that expires in 5 minutes:
   ```bash
   aws s3 presign s3://<BUCKET>/logs/a.txt --expires-in 300
   ```
   Open it in a browser, wait 5 minutes and try again.
2. Add a bucket policy that denies any request not through your VPC endpoint (do this on a test bucket only; you can lock yourself out):
   ```json
   {"Version":"2012-10-17","Statement":[{"Sid":"OnlyViaVpce","Effect":"Deny","Principal":"*","Action":"s3:*",
     "Resource":["arn:aws:s3:::<BUCKET>","arn:aws:s3:::<BUCKET>/*"],
     "Condition":{"StringNotEquals":{"aws:SourceVpce":"<VPCE_ID>"}}}]}
   ```
3. Azure: create a user delegation SAS for one blob:
   ```bash
   az storage blob generate-sas --account-name <ACCOUNT> -c data -n report.csv --permissions r \
     --expiry $(date -u -d "+15 minutes" '+%Y-%m-%dT%H:%MZ') --auth-mode login --as-user --full-uri
   ```
4. Turn off shared key access and public network access on a test account, and observe which portal views stop working.
5. Cleanup: remove the test policy and delete lab resources.

## Check yourself

```quiz
? Which Azure SAS type is recommended because it is signed with Entra ID credentials rather than the account key?
- Account SAS
- Service SAS
* User delegation SAS
- Stored access policy
> User delegation SAS avoids distributing or depending on account keys and can be revoked by revoking the delegation key.

? A mobile app must upload large videos to S3 without passing them through the backend. What do you design?
- Make the bucket public-write
* The backend issues a short-lived presigned URL (or presigned POST) and the app uploads directly
- Embed IAM user keys in the app
- Use S3 Transfer Acceleration only
> Presigned requests grant narrowly scoped, time-limited permission for that upload.

? How do you ensure an S3 bucket can only be accessed from inside a specific VPC?
- A security group on the bucket
* A bucket policy that denies requests unless aws:SourceVpce or aws:SourceVpc matches, used with a VPC endpoint
- A NACL
- Enable Block Public Access
> Bucket policies can require the request to arrive through a particular VPC endpoint.
```

## Go deeper

- [S3 Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html)
- [Grant limited access with SAS](https://learn.microsoft.com/azure/storage/common/storage-sas-overview)
- [Azure Storage security recommendations](https://learn.microsoft.com/azure/storage/blobs/security-recommendations)

---
day: 24
title: Data transfer and hybrid storage
summary: DataSync, Storage Gateway and Transfer Family versus AzCopy, Azure File Sync, Data Box and Storage Mover.
time: 2 h
aws: [DataSync, Storage Gateway, Transfer Family, S3 Transfer Acceleration]
azure: [AzCopy, Azure File Sync, Data Box, Azure Storage Mover, SFTP for Blob]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Migrations stall on data. Moving 200 TB over a 1 Gbps link takes about three weeks at full speed. Architects plan transfer methods, cut-over windows and hybrid access early.

## Key concepts

| Scenario | AWS | Azure |
|---|---|---|
| Online bulk copy NFS/SMB/HDFS → cloud, scheduled and verified | DataSync | Azure Storage Mover, AzCopy |
| Keep on-prem apps using file/block/tape protocols, backed by cloud | Storage Gateway (S3 File, Volume, Tape) | Azure File Sync (Windows file servers) |
| Managed SFTP/FTPS endpoint into object storage | Transfer Family | SFTP support for Blob Storage |
| Offline transfer of huge datasets | Snowball Edge devices are being retired: check current availability, otherwise use Direct Connect + DataSync or a partner service | **Azure Data Box** family |
| Faster uploads from far away | S3 Transfer Acceleration, multipart upload | AzCopy with high concurrency |
| Database migration | DMS (Day 30) | Azure Database Migration Service (Day 30) |

- **Transfer time ≈ data size ÷ effective bandwidth.** 100 TB over 1 Gbps at 80% utilisation ≈ 11–12 days. Over a 100 Mbps link it's months, which is why offline devices exist.

## Architect's lens

- Plan a **two-phase migration**: bulk seed (online or offline), then incremental syncs, then a short cut-over with a final delta.
- Check **bandwidth contention**: throttle transfers during business hours so you don't take down the office VPN.
- Azure File Sync is a strong answer for "branch offices need fast local access to a central file share" (cloud tiering keeps hot files local).
- **Exam trap:** "on-prem application must keep using NFS but data should end up in S3" → Storage Gateway S3 File Gateway.

## Hands-on lab

1. Install AzCopy (or use Cloud Shell, where it's preinstalled) and copy a local folder to Blob with Entra auth:
   ```bash
   azcopy login
   azcopy copy ./photos "https://<ACCOUNT>.blob.core.windows.net/data/photos" --recursive
   azcopy sync ./photos "https://<ACCOUNT>.blob.core.windows.net/data/photos" --delete-destination=true
   ```
2. AWS: sync a folder to S3 and compare with DataSync's features (verification, scheduling, bandwidth limits):
   ```bash
   aws s3 sync ./photos s3://<BUCKET>/photos --storage-class STANDARD_IA
   ```
3. Calculation drill: estimate transfer times for 20 TB, 200 TB and 2 PB over 500 Mbps and 10 Gbps links, and pick a method for each.
4. Cleanup: delete the copied data.

## Check yourself

```quiz
? A company must move 80 TB of NFS data to Amazon EFS over a 10 Gbps Direct Connect link, with integrity checks and scheduling. Which service?
* AWS DataSync
- Storage Gateway Volume Gateway
- S3 Transfer Acceleration
- AWS Transfer Family
> DataSync moves file data online with verification, scheduling and bandwidth control.

? Branch offices need fast local access to a central Azure file share and limited local disk. What fits?
- Azure Data Box
* Azure File Sync with cloud tiering on a local Windows server
- AzCopy nightly
- Blob Storage SFTP
> File Sync caches hot files locally and tiers cold files to Azure Files.

? Roughly how long does 100 TB take over a dedicated 1 Gbps link at about 80% utilisation?
- About 1 day
* About 11–12 days
- About 3 months
- About 1 hour
> 100 TB ≈ 800,000 Gb; at 0.8 Gbps that's ~1,000,000 seconds ≈ 11.6 days.
```

## Go deeper

- [AWS DataSync](https://docs.aws.amazon.com/datasync/latest/userguide/what-is-datasync.html)
- [Azure File Sync](https://learn.microsoft.com/azure/storage/file-sync/file-sync-introduction)
- [Azure Data Box](https://learn.microsoft.com/azure/databox/data-box-overview)

---
day: 25
title: Checkpoint - AWS SAA-C03 readiness
summary: Review days 1–24 against the SAA-C03 domains, take a timed practice set, and decide when to book the exam.
time: 3 h
aws: [All services so far]
azure: []
exams: [SAA-C03]
---

## Why it matters

You've now covered most of what SAA-C03 tests except databases and integration (next two modules). A checkpoint now shows your weak spots while there's still time to fix them.

## How SAA-C03 questions work

- Scenario-based, multiple choice (one answer) or multiple response (two or more).
- Keywords decide the answer. Underline them:
  - "**least operational overhead**" → managed/serverless service.
  - "**most cost-effective**" → cheapest option that still meets every requirement.
  - "**highly available**" → multi-AZ. "**fault tolerant**" → no interruption at all.
  - "**decouple**" → SQS/SNS/EventBridge.
  - "**securely**" → IAM roles, encryption, private connectivity.
- Eliminate answers that break a stated requirement first; usually two remain. Then choose the one that does exactly what is asked with the fewest moving parts.

## Review grid

Score yourself 1–5 for each item and spend tomorrow's spare time on anything below 4:

| Domain (weight) | Topics so far |
|---|---|
| Secure (30%) | IAM evaluation, roles vs users, SCPs, KMS, Secrets Manager, S3 policies, presigned URLs, SG vs NACL, WAF/Shield, GuardDuty |
| Resilient (26%) | Multi-AZ, ASG + ELB, Route 53 failover, S3 replication, EBS snapshots |
| High-performing (24%) | Instance families, ELB types, CloudFront, Global Accelerator, EBS types, EFS/FSx |
| Cost-optimized (20%) | Savings Plans/RIs/Spot, S3 classes and lifecycle, NAT vs endpoints, right-sizing |

## Practice

1. Take the **official SAA-C03 practice question set** on AWS Skill Builder (free) under timed conditions.
2. For every wrong answer, write one line: the keyword you missed and the rule you'll apply next time.
3. Re-do the quizzes on days 6, 11, 15, 16 and 21 on this site without looking at notes.
4. Take the [SAA-C03 practice exam](../practice/saa-c03.html) in practice mode now, and again in exam mode after day 35.

## Booking advice

If you score consistently above 75% on practice sets after Module 7 (day 35), book SAA-C03 for the following week. Many experienced engineers pass after 30–40 focused days.

## Check yourself

```quiz
? A question says "with the least operational overhead". Which kind of answer usually wins?
- Self-managed software on EC2
* A managed or serverless service that meets the requirements
- The cheapest instance type
- A multi-region deployment
> Operational overhead means patching, scaling and managing servers yourself; managed services remove it.

? "Highly available" and "fault tolerant" differ how?
* Highly available tolerates brief disruption with quick recovery; fault tolerant continues with no disruption
- They mean the same thing
- Fault tolerant is cheaper
- Highly available requires multiple regions
> Fault tolerance needs redundancy with no interruption, which usually costs more than high availability.

? An answer meets every requirement but uses five services; another meets them with two managed services. Which should you pick?
- The five-service design, because it is more flexible
* The simpler design with fewer moving parts
- Neither
- Whichever is newer
> When both satisfy the requirements, exam answers favour simplicity and managed services.
```

## Go deeper

- [AWS Skill Builder](https://skillbuilder.aws/)
- [SAA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/examguides/solutions-architect-associate-03.html)
- [AWS Architecture Center](https://aws.amazon.com/architecture/)
