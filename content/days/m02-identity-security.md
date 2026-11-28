---
day: 6
title: AWS IAM in depth
summary: Principals, policies and the evaluation logic that decides every AWS API call.
time: 2.5 h
aws: [IAM, STS, IAM Access Analyzer]
azure: []
exams: [SAA-C03]
---

## Why it matters

Identity is the new perimeter. Nearly every SAA-C03 security question comes down to "who is allowed to call which API on which resource, under which conditions". If you can read a policy and predict the outcome, you will get these questions right quickly.

## Key concepts

- **Principals:** IAM users (long-lived credentials, avoid them), **IAM roles** (assumed for temporary credentials via STS), federated identities, AWS services.
- **Policy types:** identity-based (attached to users/groups/roles), **resource-based** (S3 bucket policy, KMS key policy, SQS queue policy, Lambda resource policy), permission boundaries, SCPs/RCPs, session policies.
- **Policy grammar:** `Effect`, `Action`, `Resource`, `Condition` (and `Principal` in resource policies). Conditions use global keys such as `aws:SourceIp`, `aws:PrincipalOrgID`, `aws:SecureTransport`, `aws:RequestedRegion`.
- **Evaluation logic (single account):** default deny → an explicit **Deny anywhere wins** → otherwise allowed if an identity or resource policy allows it, within any boundary/SCP limits.
- **Cross-account access:** the role's **trust policy** names who can assume it; the caller also needs `sts:AssumeRole` permission. For S3 you can alternatively use a bucket policy naming the other account.
- **Permission boundary:** a managed policy that caps what a role or user can ever get, used to let teams create their own roles safely.
- **IAM Access Analyzer:** finds resources shared outside your account or org, validates policies, and generates least-privilege policies from CloudTrail activity.

## Architect's lens

- Prefer **roles everywhere**: EC2 instance profiles, Lambda execution roles, ECS task roles, IAM Roles Anywhere for on-prem servers, OIDC federation for CI/CD. No access keys in code.
- **Least privilege is iterative:** start from AWS managed policies in dev, then generate a scoped policy from real usage with Access Analyzer before production.
- Use `aws:PrincipalOrgID` in resource policies to allow "anyone in my organization" without listing accounts.
- **Exam trap:** a bucket policy can grant access to a principal in another account, but that principal's own account must also allow it in an identity policy. Cross-account = both sides must say yes.

## Hands-on lab

1. Create a role that EC2 can assume and that can only read one bucket:
   ```bash
   cat > trust.json <<'EOF'
   {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}
   EOF
   aws iam create-role --role-name day06-reader --assume-role-policy-document file://trust.json
   cat > read-one-bucket.json <<'EOF'
   {"Version":"2012-10-17","Statement":[
     {"Effect":"Allow","Action":["s3:ListBucket"],"Resource":"arn:aws:s3:::<BUCKET>"},
     {"Effect":"Allow","Action":["s3:GetObject"],"Resource":"arn:aws:s3:::<BUCKET>/*"}]}
   EOF
   aws iam put-role-policy --role-name day06-reader --policy-name read-one-bucket --policy-document file://read-one-bucket.json
   ```
2. Use the **IAM policy simulator** (console) to test `s3:GetObject` on your bucket and on another bucket. Explain each result.
3. Add a statement that denies any request not using TLS (`"Condition":{"Bool":{"aws:SecureTransport":"false"}}`) to the bucket policy and re-test.
4. Run **Access Analyzer → Policy validation** on your policy and fix any warnings.
5. Cleanup: delete the inline policy and role.

## Check yourself

```quiz
? An identity policy allows s3:* and the bucket policy explicitly denies s3:DeleteObject for that role. Can the role delete objects?
- Yes, identity policies take precedence
* No, an explicit deny always wins
- Only with MFA
- Only from the console
> Explicit deny in any applicable policy overrides every allow.

? Which is the most secure way for an application on EC2 to call DynamoDB?
- Access keys in environment variables
- Access keys in an encrypted config file
* An IAM role attached through an instance profile
- The root user's credentials
> Instance profiles deliver short-lived, automatically rotated credentials through the instance metadata service.

? You want developers to create IAM roles for their Lambda functions without being able to escalate privileges. What do you use?
- An SCP that denies iam:*
* A permission boundary that every role they create must carry
- A resource-based policy
- Disable IAM in the account
> A permission boundary caps the maximum permissions; a condition can force it onto every role they create.
```

## Go deeper

- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [IAM Access Analyzer](https://docs.aws.amazon.com/IAM/latest/UserGuide/what-is-access-analyzer.html)
- [Permission boundaries](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html)

---
day: 7
title: Microsoft Entra ID and Azure RBAC
summary: Tenants, users, groups, Conditional Access, PIM and role assignments at the right scope.
time: 2.5 h
aws: [IAM Identity Center]
azure: [Microsoft Entra ID, Azure RBAC, Conditional Access, PIM]
exams: [AZ-104, AZ-305]
---

## Why it matters

In Azure, identity has two planes. **Microsoft Entra ID** answers "who are you?" for people and apps (including Microsoft 365). **Azure RBAC** answers "what can you do to Azure resources?". AZ-305's biggest domain is identity, governance and monitoring (25–30%).

## Key concepts

- **Tenant:** one Entra ID directory. Subscriptions trust exactly one tenant.
- **Identities:** users, groups (assigned or dynamic), **service principals** (an app's identity in a tenant), **managed identities** (service principals Azure manages for you), guests (B2B).
- **Azure RBAC:** role assignment = **security principal + role definition + scope** (management group, subscription, resource group, resource). Built-in roles: Owner, Contributor, Reader, User Access Administrator, plus hundreds of service roles (Storage Blob Data Reader, Key Vault Secrets User...).
- **Control plane vs data plane:** Contributor can manage a storage account but cannot read blobs unless it also has a data role (or uses keys). This distinction shows up constantly in exams.
- **Entra roles** (Global Administrator, User Administrator...) manage the directory, not Azure resources.
- **Conditional Access:** if/then policies on sign-in (user, app, device, location, risk) → require MFA, compliant device, or block.
- **Privileged Identity Management (PIM):** just-in-time, time-bound, approval-based activation of privileged roles, with access reviews.
- **Hybrid identity:** Entra Connect Sync or Cloud Sync from on-prem AD, with password hash sync (recommended default), pass-through authentication, or federation.

| Need | AWS | Azure |
|---|---|---|
| Workforce SSO | IAM Identity Center | Microsoft Entra ID |
| Permission bundle | Permission set / IAM policy | Role definition |
| Assign at a scope | Account assignment | Role assignment at MG/sub/RG/resource |
| Just-in-time admin | Temporary elevated access (TEAM) or Identity Center + approvals | PIM |
| Customer identity (CIAM) | Amazon Cognito | Microsoft Entra External ID (Azure AD B2C closed to new customers in May 2025) |

## Architect's lens

- Assign roles to **groups**, not people, at the **highest scope that is still least privilege**.
- Use **PIM** for Owner/Contributor at subscription scope and for Global Administrator. Nobody should hold standing admin.
- Two "break-glass" emergency accounts, excluded from Conditional Access, with alerts on every sign-in.
- **Exam trap:** "users must use MFA only when off the corporate network" → Conditional Access with named locations, not per-user MFA.

## Hands-on lab

1. Create a group and give it Reader on a resource group:
   ```bash
   az group create -n rg-day07 -l australiaeast
   az ad group create --display-name sg-day07-readers --mail-nickname sgday07readers
   GROUP_ID=$(az ad group show -g sg-day07-readers --query id -o tsv)
   az role assignment create --assignee-object-id $GROUP_ID --assignee-principal-type Group \
     --role Reader --scope $(az group show -n rg-day07 --query id -o tsv)
   az role assignment list -g rg-day07 -o table
   ```
2. Create a storage account in the group and try to list blobs with `--auth-mode login` as a Contributor-only user. Then add **Storage Blob Data Reader** and try again.
3. Browse **Entra ID → Security → Conditional Access → Templates** and read "Require MFA for admins" (creating policies needs Entra ID P1; reading the templates doesn't).
4. Cleanup: `az group delete -n rg-day07 --yes` and delete the group.

## Check yourself

```quiz
? A user is Contributor on a storage account but gets "authorization failed" listing blobs with Entra ID auth. Why?
- Contributor is read-only
* Contributor is a control-plane role; reading blob data needs a data-plane role such as Storage Blob Data Reader
- The storage account has no public IP
- MFA is required for storage
> Management actions and data access are separate. Assign a Storage Blob Data role for data access.

? What is the best way to give admins Owner on production only when they need it?
- Create separate admin accounts with permanent Owner
* Make them eligible for Owner through PIM with approval and time limits
- Use Conditional Access to block Owner
- Assign Owner to the subscription's managed identity
> PIM provides just-in-time, audited, time-bound activation.

? Which component of an Azure role assignment determines where permissions apply?
- Role definition
- Security principal
* Scope
- Tenant
> Scope (management group, subscription, resource group or resource) sets where the role's actions apply, and it inherits downward.
```

## Go deeper

- [What is Microsoft Entra ID?](https://learn.microsoft.com/entra/fundamentals/whatis)
- [Azure RBAC overview](https://learn.microsoft.com/azure/role-based-access-control/overview)
- [Privileged Identity Management](https://learn.microsoft.com/entra/id-governance/privileged-identity-management/pim-configure)

---
day: 8
title: Workload identity - roles, managed identities and federation
summary: How code authenticates without secrets on AWS and Azure, including GitHub Actions and cross-cloud federation.
time: 2.5 h
aws: [IAM roles, STS, IAM Roles Anywhere, OIDC providers]
azure: [Managed identities, Service principals, Workload identity federation]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Leaked secrets are the most common cloud breach. Modern architectures give every workload an identity that the platform issues and rotates. The architect's job is to make "no long-lived keys" the default path.

## Key concepts

| Scenario | AWS | Azure |
|---|---|---|
| VM / server | Instance profile (role) | System- or user-assigned managed identity |
| Serverless function | Lambda execution role | Function app managed identity |
| Containers | ECS task role, EKS Pod Identity / IRSA | AKS Workload Identity, Container Apps managed identity |
| CI/CD pipeline | OIDC identity provider + role trust (GitHub, GitLab) | Workload identity federation on an app registration or user-assigned identity |
| On-prem server | IAM Roles Anywhere (X.509 certs) | Azure Arc-enabled server managed identity |
| Cross-cloud (Azure → AWS) | `AssumeRoleWithWebIdentity` trusting Entra-issued tokens | — |
| Cross-cloud (AWS → Azure) | — | Federated credential trusting an external OIDC issuer |

- **System-assigned** managed identity lives and dies with the resource. **User-assigned** is a standalone resource you can share across resources and pre-authorise before deployment.
- **Federation** exchanges a short-lived token from a trusted issuer (GitHub's OIDC endpoint, an EKS cluster, Entra ID) for cloud credentials. No secret is stored anywhere.

## Architect's lens

- For pipelines, restrict the trust to a **specific repo and branch or environment** (`sub` claim such as `repo:org/app:environment:prod`). A trust on `repo:org/*` lets any repo deploy to prod.
- Prefer **user-assigned** identities when many resources need the same access or when you need the identity to exist before the resource (common with Key Vault access in IaC).
- Map identities to **one role per workload**; avoid sharing a role across unrelated apps.

## Hands-on lab: GitHub Actions to both clouds without secrets

1. AWS: add GitHub as an OIDC provider and a role that trusts one repo:
   ```bash
   aws iam create-open-id-connect-provider --url https://token.actions.githubusercontent.com \
     --client-id-list sts.amazonaws.com
   cat > gh-trust.json <<'EOF'
   {"Version":"2012-10-17","Statement":[{"Effect":"Allow",
    "Principal":{"Federated":"arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"},
    "Action":"sts:AssumeRoleWithWebIdentity",
    "Condition":{"StringEquals":{"token.actions.githubusercontent.com:aud":"sts.amazonaws.com"},
                 "StringLike":{"token.actions.githubusercontent.com:sub":"repo:<YOUR_GH_USER>/<REPO>:ref:refs/heads/main"}}}]}
   EOF
   aws iam create-role --role-name gh-deploy --assume-role-policy-document file://gh-trust.json
   ```
2. Azure: create a user-assigned identity with a federated credential:
   ```bash
   az group create -n rg-day08 -l australiaeast
   az identity create -g rg-day08 -n id-gh-deploy
   az identity federated-credential create -g rg-day08 --identity-name id-gh-deploy -n gh-main \
     --issuer https://token.actions.githubusercontent.com \
     --subject repo:<YOUR_GH_USER>/<REPO>:ref:refs/heads/main --audiences api://AzureADTokenExchange
   ```
3. In a test repo, add a workflow with `permissions: id-token: write` that runs `aws-actions/configure-aws-credentials` (with `role-to-assume`) and `azure/login` (with `client-id`, `tenant-id`, `subscription-id`), then `aws sts get-caller-identity` and `az account show`.
4. Cleanup: delete the role, OIDC provider, identity and resource group.

## Check yourself

```quiz
? A GitHub Actions workflow must deploy to AWS. What is the most secure approach?
- Store an IAM user's access keys as repository secrets
* Trust GitHub's OIDC provider in an IAM role, scoped to the repo and branch
- Use the root account keys in an encrypted secret
- Run the deploy from an EC2 instance with a public IP
> OIDC federation issues short-lived credentials per run and no secret exists to leak.

? Several Azure Functions apps need the same access to a Key Vault, and access must exist before the apps are deployed. Which identity type fits?
- System-assigned managed identity on each app
* One user-assigned managed identity shared by the apps
- A service principal with a client secret
- The Key Vault's own identity
> User-assigned identities are independent resources: create and authorise them first, then attach to many apps.

? What does a too-broad sub condition such as repo:myorg/* allow?
- Only pull requests to deploy
* Any repository in the organization to assume the role
- Only the main branch to deploy
- Nothing, it is invalid
> The sub claim identifies repo and ref. Wildcards widen the trust to every repo in the org.
```

## Go deeper

- [Managed identities for Azure resources](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview)
- [Workload identity federation](https://learn.microsoft.com/entra/workload-id/workload-identity-federation)
- [IAM OIDC identity providers](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)

---
day: 9
title: Secrets, keys and encryption
summary: KMS, Secrets Manager and Parameter Store versus Key Vault, and how envelope encryption actually works.
time: 2 h
aws: [KMS, Secrets Manager, Systems Manager Parameter Store, ACM, CloudHSM]
azure: [Key Vault, Managed HSM, Azure Dedicated HSM]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Compliance questions ("customer-managed keys", "rotate every 90 days", "keys must never leave an HSM") are guaranteed on both exams, and real audits ask the same things.

## Key concepts

- **Envelope encryption:** data is encrypted with a data key; the data key is encrypted with a key-encryption key (KEK) held in KMS or Key Vault. You store the encrypted data key next to the data. Rotating the KEK doesn't require re-encrypting all data.
- **Key ownership levels:** provider-managed keys (default, zero effort) → **customer-managed keys (CMK)** in KMS/Key Vault (you control policy, rotation, deletion) → keys in a dedicated HSM or imported key material (BYOK) → external key stores (HYOK).
- **Secrets** (database passwords, API keys) are different from **keys**: secrets are retrieved by apps; keys mostly stay inside the service and do crypto operations.

| Capability | AWS | Azure |
|---|---|---|
| Managed keys | KMS (customer managed keys, automatic rotation) | Key Vault keys (rotation policy) |
| Single-tenant HSM | CloudHSM, KMS custom key store | Managed HSM, Dedicated HSM |
| Secrets with rotation | Secrets Manager (Lambda rotation, native for RDS) | Key Vault secrets (Event Grid near-expiry events + Function) |
| Cheap config/params | SSM Parameter Store (SecureString) | App Configuration (+ Key Vault references) |
| TLS certificates | ACM (free public certs for ALB/CloudFront) | Key Vault certificates, App Service managed certs |
| Access control | Key policy + IAM (+ grants) | Azure RBAC (recommended) or legacy access policies |

## Architect's lens

- **KMS key policies are the root of trust.** If the key policy doesn't allow the account, IAM policies alone can't grant use of the key.
- For Key Vault, use the **RBAC permission model**, private endpoints, soft delete and **purge protection** (required for many CMK scenarios like storage and SQL TDE).
- Secrets Manager costs per secret per month; Parameter Store standard parameters are free. Use Secrets Manager when you need rotation or cross-account sharing.
- **Exam trap:** "encrypt in transit and at rest with keys the company controls, with audit of every use" → KMS CMK + CloudTrail, or Key Vault CMK + diagnostic logs.

## Hands-on lab

1. AWS: create a key, encrypt and decrypt locally:
   ```bash
   KEY_ID=$(aws kms create-key --description day09 --query KeyMetadata.KeyId --output text)
   aws kms enable-key-rotation --key-id $KEY_ID
   echo "hello architect" > msg.txt
   aws kms encrypt --key-id $KEY_ID --plaintext fileb://msg.txt --query CiphertextBlob --output text | base64 -d > msg.enc
   aws kms decrypt --ciphertext-blob fileb://msg.enc --query Plaintext --output text | base64 -d
   aws secretsmanager create-secret --name day09/db --secret-string '{"user":"app","password":"Ch4ngeMe!"}'
   ```
2. Azure: create an RBAC-mode vault, give yourself Secrets Officer, store and read a secret:
   ```bash
   az group create -n rg-day09 -l australiaeast
   az keyvault create -g rg-day09 -n kv-day09-$RANDOM --enable-rbac-authorization true --enable-purge-protection true
   KV=$(az keyvault list -g rg-day09 --query [0].name -o tsv)
   az role assignment create --role "Key Vault Secrets Officer" --assignee $(az ad signed-in-user show --query id -o tsv) \
     --scope $(az keyvault show -n $KV --query id -o tsv)
   az keyvault secret set --vault-name $KV -n db-password --value 'Ch4ngeMe!'
   az keyvault secret show --vault-name $KV -n db-password --query value -o tsv
   ```
3. Cleanup: schedule key deletion (`aws kms schedule-key-deletion --key-id $KEY_ID --pending-window-in-days 7`), delete the secret with `--force-delete-without-recovery`, delete the resource group. Note that purge protection keeps the vault name reserved for its retention period.

## Check yourself

```quiz
? Why is envelope encryption used instead of sending all data to KMS or Key Vault?
- KMS cannot encrypt data
* Sending large data is slow and size-limited; data keys encrypt locally and only the small data key is wrapped by the KEK
- It removes the need for key rotation
- It is required for TLS
> Services encrypt data locally with a data key; only the data key goes to KMS/Key Vault to be wrapped.

? An app needs a database password rotated automatically every 30 days on AWS. Which service fits best?
- SSM Parameter Store standard parameter
* AWS Secrets Manager with rotation enabled
- KMS with automatic key rotation
- An S3 object encrypted with SSE-KMS
> Secrets Manager rotates secrets on a schedule, natively for RDS and with a Lambda function for others.

? Which Key Vault setting prevents a deleted vault or key from being permanently removed during its retention period?
- Soft delete alone
* Purge protection
- RBAC authorization
- Private endpoint
> Purge protection blocks permanent deletion until the retention period ends, which CMK scenarios require.
```

## Go deeper

- [AWS KMS concepts](https://docs.aws.amazon.com/kms/latest/developerguide/concepts.html)
- [Azure Key Vault overview](https://learn.microsoft.com/azure/key-vault/general/overview)
- [Secrets Manager rotation](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html)

---
day: 10
title: Threat detection, posture management and edge protection
summary: GuardDuty, Security Hub, Inspector and WAF on AWS versus Defender for Cloud, Sentinel and Azure WAF, and the review of week 2.
time: 2.5 h
aws: [GuardDuty, Security Hub, Inspector, Macie, AWS WAF, Shield, CloudTrail]
azure: [Defender for Cloud, Microsoft Sentinel, Azure WAF, DDoS Protection, Activity log]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Prevention fails eventually. Architects design detection and response in from the start: every account and subscription sends security signals to a central place, and someone gets paged.

## Key concepts

| Job | AWS | Azure |
|---|---|---|
| API audit log | CloudTrail (org trail to a log archive account) | Activity log (control plane) + resource logs |
| Threat detection | GuardDuty (VPC flow, DNS, CloudTrail, EKS, S3, malware, runtime) | Microsoft Defender for Cloud workload plans (Servers, Storage, SQL, Containers, Key Vault...) |
| Posture / benchmark checks | Security Hub (CIS, AWS Foundational Security Best Practices) | Defender for Cloud secure score + regulatory compliance |
| Vulnerability scanning | Amazon Inspector (EC2, ECR images, Lambda) | Defender for Servers / Defender for Containers vulnerability assessment |
| Sensitive data discovery | Amazon Macie (S3) | Microsoft Purview / Defender for Storage sensitive data threat detection |
| SIEM / SOAR | Security Lake + partner SIEM, or OpenSearch | Microsoft Sentinel |
| Web application firewall | AWS WAF (on CloudFront, ALB, API Gateway, AppSync) | Azure WAF (on Front Door, Application Gateway) |
| DDoS | Shield Standard (free), Shield Advanced | DDoS Network Protection / IP Protection (basic infrastructure protection is free) |

## Architect's lens

- **Delegated administrator pattern:** enable GuardDuty, Security Hub, Inspector and Macie org-wide from a dedicated security account. In Azure, enable Defender plans by policy at management group scope and connect Sentinel to a central Log Analytics workspace.
- **Defence in depth at the edge:** CDN/WAF (managed rule sets + rate limiting) → load balancer → app. Keep origins private so the edge can't be bypassed (CloudFront origin access control / VPC origins; Front Door Private Link or `X-Azure-FDID` header check).
- Note: **AWS WAF Classic** reached end of support in October 2026. New designs use the current AWS WAF.
- **Exam trap:** "detect compromised EC2 instances communicating with known bad IPs" → GuardDuty, not Inspector (Inspector finds vulnerabilities, not active threats).

## Hands-on lab

1. AWS: enable GuardDuty and Security Hub in your study account, then generate sample findings:
   ```bash
   DET=$(aws guardduty create-detector --enable --query DetectorId --output text)
   aws guardduty create-sample-findings --detector-id $DET
   aws securityhub enable-security-hub --enable-default-standards
   ```
2. Open GuardDuty findings in the console and pick one. Write down: what happened, how you'd auto-respond (EventBridge rule → Lambda that isolates the instance's security group).
3. Azure: open **Defender for Cloud → Environment settings**, review the plans (keep paid plans off unless you're on a trial), then look at **Recommendations** and the secure score.
4. Cleanup: disable GuardDuty (`aws guardduty delete-detector --detector-id $DET`) and Security Hub (`aws securityhub disable-security-hub`) to avoid charges after the trial.

## Week 2 review

Explain, out loud and in under a minute each: IAM policy evaluation; the difference between Entra roles and Azure RBAC roles; how a GitHub workflow deploys without secrets; envelope encryption; where security findings go in a 50-account organization.

## Check yourself

```quiz
? Which AWS service detects an EC2 instance mining cryptocurrency or calling known command-and-control domains?
* Amazon GuardDuty
- Amazon Inspector
- AWS Config
- Amazon Macie
> GuardDuty analyses flow logs, DNS logs and CloudTrail to detect active threats.

? Where should AWS WAF be attached to protect a global website served through CloudFront with an ALB origin?
- On the EC2 instances
* On the CloudFront distribution, with the ALB accepting traffic only from CloudFront
- On the VPC
- On the Route 53 hosted zone
> Filter at the edge and lock the origin down so attackers can't bypass the WAF.

? Which Azure service is the cloud-native SIEM?
- Defender for Cloud
- Azure Monitor
* Microsoft Sentinel
- Azure Policy
> Sentinel collects, correlates and responds to security events using Log Analytics workspaces.
```

## Go deeper

- [Amazon GuardDuty](https://docs.aws.amazon.com/guardduty/latest/ug/what-is-guardduty.html)
- [Microsoft Defender for Cloud](https://learn.microsoft.com/azure/defender-for-cloud/defender-for-cloud-introduction)
- [AWS Security Reference Architecture](https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/welcome.html)
