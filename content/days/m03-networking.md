---
day: 11
title: VPC and VNet fundamentals
summary: CIDR planning, subnets, route tables, internet and NAT gateways, and Azure's new private-by-default subnets.
time: 2.5 h
aws: [VPC, Subnets, Route tables, Internet gateway, NAT gateway]
azure: [Virtual Network, Subnets, Route tables (UDR), NAT Gateway]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

Networking is where cloud designs most often go wrong, because the mistakes (overlapping CIDRs, public subnets for databases, no egress plan) are hard to fix later. Both exams test this heavily.

## Key concepts

- **CIDR planning:** pick non-overlapping private ranges for every VPC/VNet *and* on-prem network you might ever connect. A /16 per environment per region is common; keep a central IP address plan (AWS VPC IPAM, Azure Virtual Network Manager IPAM).
- **AWS VPC:** regional. **Subnets are zonal** (one subnet = one AZ). A subnet is "public" only because its route table sends `0.0.0.0/0` to an **internet gateway**. Private subnets reach the internet through a **NAT gateway** (zonal, so deploy one per AZ for resilience). AWS reserves 5 IPs per subnet.
- **Azure VNet:** regional. **Subnets span all zones** in the region. Azure adds system routes automatically; you override with **user-defined routes (UDRs)** in route tables. Azure reserves 5 IPs per subnet.
- **Default outbound access is gone for new VNets.** Since 31 March 2026, subnets in newly created VNets are **private by default**: VMs get no implicit internet egress. Use an explicit method: **NAT Gateway** (recommended), a load balancer outbound rule, a public IP on the VM, or a firewall/NVA via UDR.
- **IPv6:** both support dual-stack; AWS has egress-only internet gateways for IPv6-only outbound.

| | AWS | Azure |
|---|---|---|
| Private network | VPC | VNet |
| Subnet scope | One AZ | Whole region (all zones) |
| Internet path | Internet gateway + route | System route (inbound needs a public IP/LB) |
| Outbound for private workloads | NAT gateway per AZ | NAT Gateway (zonal or zone-redundant SKUs) |
| Custom routing | Route tables per subnet | Route tables (UDR) per subnet |
| Admin access without public IPs | SSM Session Manager, EC2 Instance Connect Endpoint | Azure Bastion |

## Architect's lens

- **Three-tier subnet pattern:** public (load balancers, NAT), private app, private data, across at least two zones. Only the load balancer is internet-facing.
- **NAT costs add up:** NAT gateways charge per hour and per GB. Use **gateway VPC endpoints** for S3 and DynamoDB (free) and service endpoints/private endpoints in Azure to keep platform traffic off NAT.
- **Exam trap:** "instances in a private subnet can't download patches" → missing NAT gateway route (AWS) or missing explicit outbound on a new VNet (Azure).

## Hands-on lab

1. AWS: build a two-AZ VPC quickly with the console wizard (**VPC and more**: 2 AZs, 2 public + 2 private subnets, 1 NAT gateway per AZ), then inspect what it created:
   ```bash
   aws ec2 describe-route-tables --filters Name=vpc-id,Values=<VPC_ID> \
     --query "RouteTables[].{id:RouteTableId,routes:Routes[].[DestinationCidrBlock,GatewayId,NatGatewayId]}"
   ```
2. Azure: create a VNet with app and data subnets and a NAT Gateway on the app subnet:
   ```bash
   az group create -n rg-day11 -l australiaeast
   az network vnet create -g rg-day11 -n vnet-day11 --address-prefixes 10.20.0.0/16 \
     --subnet-name snet-app --subnet-prefixes 10.20.1.0/24
   az network vnet subnet create -g rg-day11 --vnet-name vnet-day11 -n snet-data --address-prefixes 10.20.2.0/24
   az network public-ip create -g rg-day11 -n pip-nat --sku Standard --zone 1 2 3
   az network nat gateway create -g rg-day11 -n nat-day11 --public-ip-addresses pip-nat
   az network vnet subnet update -g rg-day11 --vnet-name vnet-day11 -n snet-app --nat-gateway nat-day11
   az network vnet subnet show -g rg-day11 --vnet-name vnet-day11 -n snet-app --query "{nat:natGateway.id, defaultOutbound:defaultOutboundAccess}"
   ```
3. Draw both networks (boxes for VPC/VNet, subnets per zone, gateways, routes). This drawing is the base for days 12–15.
4. Cleanup: **delete the NAT gateways first** (they are the expensive part), then the VPC; `az group delete -n rg-day11 --yes`.

## Check yourself

```quiz
? What makes an AWS subnet public?
- It has instances with public IPs
* Its route table has a default route to an internet gateway
- It is in the first availability zone
- It has a network ACL allowing all traffic
> Public vs private is purely a routing decision.

? A VM in a subnet of a VNet created in mid-2026 can't reach the internet, and it has no public IP. What is the recommended fix?
- Enable default outbound access on the VNet
* Attach a NAT Gateway to the subnet
- Add an NSG rule allowing outbound 443
- Move the VM to a public subnet
> New VNets have private subnets by default, so an explicit outbound method is needed; NAT Gateway is the recommended one.

? Private EC2 instances download large amounts of data from S3 and the NAT bill is high. What reduces cost?
- Move instances to a public subnet
* Add an S3 gateway VPC endpoint to the private route tables
- Use a larger NAT gateway
- Enable S3 Transfer Acceleration
> Gateway endpoints for S3 and DynamoDB are free and keep that traffic off the NAT gateway.
```

## Go deeper

- [How Amazon VPC works](https://docs.aws.amazon.com/vpc/latest/userguide/how-it-works.html)
- [Azure Virtual Network overview](https://learn.microsoft.com/azure/virtual-network/virtual-networks-overview)
- [Default outbound access in Azure](https://learn.microsoft.com/azure/virtual-network/ip-services/default-outbound-access)

---
day: 12
title: Network security - security groups, NACLs, NSGs and firewalls
summary: Stateful and stateless filtering, application security groups, and when you need a managed firewall.
time: 2 h
aws: [Security groups, Network ACLs, AWS Network Firewall, VPC Flow Logs]
azure: [NSGs, Application security groups, Azure Firewall, VNet flow logs]
exams: [SAA-C03, AZ-104, AZ-305]
---

## Why it matters

"Allow only the web tier to talk to the database on 5432" is a requirement you will implement in every design. Knowing which control does what (and which is stateful) is a guaranteed exam topic.

## Key concepts

| | AWS Security Group | AWS Network ACL | Azure NSG | Azure Firewall / AWS Network Firewall |
|---|---|---|---|---|
| Attached to | ENI (instance) | Subnet | Subnet and/or NIC | Central hub, traffic routed through it |
| Stateful? | Yes | **No** (return traffic needs rules) | Yes | Yes |
| Rules | Allow only | Allow and deny, numbered order | Allow and deny, priority order | L3–L7, FQDN filtering, TLS inspection (Premium) |
| Reference other groups | Yes (SG IDs) | No | Yes via **application security groups** and service tags | IP groups, FQDN tags |

- **Service tags (Azure)** such as `Storage.AustraliaEast`, `AzureLoadBalancer` and **AWS managed prefix lists** stand in for provider IP ranges.
- **Flow logs:** VPC Flow Logs and Azure VNet flow logs (NSG flow logs are being retired in favour of VNet flow logs) feed troubleshooting and threat detection.
- **Centralised inspection:** route spoke traffic through Azure Firewall in a hub, or AWS Network Firewall in an inspection VPC behind Transit Gateway. Gateway Load Balancer inserts third-party appliances transparently.

## Architect's lens

- Reference **groups, not IPs**: allow the DB security group inbound from the app security group ID; in Azure, put app NICs in `asg-app` and DB NICs in `asg-db` and write `asg-app → asg-db : 5432`.
- Use NACLs sparingly (coarse subnet-level denies, such as blocking a known bad range). Most teams leave them default.
- Add a firewall when you need **egress FQDN allow-listing**, IDS/IPS, or central logging of all east-west traffic. It is a significant fixed cost (hourly + per GB), so justify it.
- **Exam trap:** a NACL allows inbound 443 but clients time out → the outbound ephemeral port range (1024–65535) isn't allowed, because NACLs are stateless.

## Hands-on lab

1. AWS: create two security groups, app and db, and allow db only from app:
   ```bash
   APP_SG=$(aws ec2 create-security-group --group-name sg-app --description app --vpc-id <VPC_ID> --query GroupId --output text)
   DB_SG=$(aws ec2 create-security-group --group-name sg-db --description db --vpc-id <VPC_ID> --query GroupId --output text)
   aws ec2 authorize-security-group-ingress --group-id $DB_SG --protocol tcp --port 5432 --source-group $APP_SG
   ```
2. Azure: create ASGs and an NSG rule that references them:
   ```bash
   az group create -n rg-day12 -l australiaeast
   az network asg create -g rg-day12 -n asg-app
   az network asg create -g rg-day12 -n asg-db
   az network nsg create -g rg-day12 -n nsg-data
   az network nsg rule create -g rg-day12 --nsg-name nsg-data -n allow-app-to-db --priority 200 \
     --source-asgs asg-app --destination-asgs asg-db --destination-port-ranges 5432 --protocol Tcp --access Allow
   az network nsg rule list -g rg-day12 --nsg-name nsg-data --include-default -o table
   ```
3. Read the default NSG rules in the output. Which one lets VMs in the same VNet talk to each other? (`AllowVnetInBound`.)
4. Cleanup: delete the security groups and the resource group.

## Check yourself

```quiz
? Which AWS control is stateless?
- Security group
* Network ACL
- AWS Network Firewall
- Route table
> NACLs evaluate each direction separately, so return traffic needs its own rule.

? You want NSG rules to follow VMs by role instead of by IP address. What do you use?
- Service tags
* Application security groups
- Route tables
- Private endpoints
> ASGs group NICs by workload role, so rules don't change when IPs do.

? A security team requires outbound web traffic from all workloads to be limited to an allow-list of domains. What do you add?
- More NSG rules
- Security group egress rules
* A central firewall (Azure Firewall or AWS Network Firewall) with FQDN rules, and routes forcing egress through it
- A NAT gateway
> NSGs and security groups work on IPs and ports. FQDN filtering needs a firewall.
```

## Go deeper

- [Security group rules](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html)
- [Network security groups](https://learn.microsoft.com/azure/virtual-network/network-security-groups-overview)
- [Azure Firewall](https://learn.microsoft.com/azure/firewall/overview)

---
day: 13
title: Connecting networks - peering, transit and private access to services
summary: VPC peering, Transit Gateway and PrivateLink versus VNet peering, hub-and-spoke, Virtual WAN and private endpoints.
time: 2.5 h
aws: [VPC peering, Transit Gateway, PrivateLink, VPC endpoints, Cloud WAN]
azure: [VNet peering, Hub-spoke, Virtual WAN, Private Endpoint, Private Link service, Virtual Network Manager]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Enterprises have tens or hundreds of networks. The connectivity model you choose decides cost, security inspection points and how painful growth will be.

## Key concepts

- **Peering** (both clouds) connects two networks privately over the provider backbone. It is **non-transitive**: A↔B and B↔C does not give A↔C.
- **AWS Transit Gateway:** a regional router that many VPCs and VPNs attach to, with route tables for segmentation; peer TGWs across regions. **AWS Cloud WAN** manages a global network from one policy.
- **Azure hub-and-spoke:** a hub VNet holds shared services (firewall, VPN/ExpressRoute gateway, Bastion); spokes peer to it with "use remote gateway". Spoke-to-spoke goes through the hub firewall via UDRs. **Virtual WAN** is Microsoft-managed hubs with built-in transit; **Virtual Network Manager** automates peering topologies and security admin rules at scale.
- **Private access to PaaS:**
  - AWS **gateway endpoints** (S3, DynamoDB, route-table based, free) and **interface endpoints** (PrivateLink ENIs with private IPs for most services, charged).
  - Azure **Private Endpoint** (a NIC with a private IP for one PaaS resource) vs **service endpoints** (keep traffic on the backbone and let the resource firewall allow a subnet; the resource keeps its public endpoint).
- **Exposing your own service privately:** AWS PrivateLink endpoint service (behind an NLB) ↔ Azure Private Link service (behind a Standard Load Balancer).

## Architect's lens

- **Private DNS is the hard part.** A private endpoint only works if clients resolve the service name to the private IP: Azure private DNS zones such as `privatelink.blob.core.windows.net` linked to the VNets (centralised in the hub), AWS interface endpoints with private DNS enabled, plus Route 53 Resolver/Azure DNS Private Resolver for hybrid.
- Choose by scale: a handful of VPCs → peering; dozens → Transit Gateway; global multi-region → Cloud WAN. Azure: small → hub-spoke; many regions and branches → Virtual WAN.
- Peering has no hourly cost but charges for data; TGW charges per attachment-hour and per GB. Factor this in.
- **Exam trap:** "VPCs have overlapping CIDRs but must share one service" → PrivateLink (works with overlapping ranges), not peering.

## Hands-on lab

1. Azure: build a hub and two spokes, peer them and check effective routes:
   ```bash
   az group create -n rg-day13 -l australiaeast
   for n in hub:10.0.0.0/16 spoke1:10.1.0.0/16 spoke2:10.2.0.0/16; do
     name=${n%%:*}; cidr=${n##*:}
     az network vnet create -g rg-day13 -n vnet-$name --address-prefixes $cidr --subnet-name default --subnet-prefixes ${cidr%.0.0/16}.1.0/24
   done
   for s in spoke1 spoke2; do
     az network vnet peering create -g rg-day13 -n hub-to-$s --vnet-name vnet-hub --remote-vnet vnet-$s --allow-vnet-access --allow-forwarded-traffic
     az network vnet peering create -g rg-day13 -n $s-to-hub --vnet-name vnet-$s --remote-vnet vnet-hub --allow-vnet-access --allow-forwarded-traffic
   done
   az network vnet peering list -g rg-day13 --vnet-name vnet-hub -o table
   ```
2. Explain why spoke1 can't reach spoke2 yet, and what you'd add (a firewall or NVA in the hub, plus UDRs in each spoke pointing `10.0.0.0/8` at it).
3. Add a storage account with a private endpoint in spoke1 and a private DNS zone linked to the hub and spokes (portal wizard is fine). Resolve the blob hostname from a VM or Cloud Shell in the VNet if you have one.
4. AWS (reading exercise if you want to save cost): read the Transit Gateway route table docs and sketch a segmentation design with `prod`, `nonprod` and `shared` route tables.
5. Cleanup: `az group delete -n rg-day13 --yes`.

## Check yourself

```quiz
? VNet A peers with B, and B peers with C. Can A reach C?
- Yes, peering is transitive
* No, peering is non-transitive unless traffic is routed through an appliance in B or a Virtual WAN hub
- Only if all are in the same region
- Only for IPv6
> Peering is non-transitive on both clouds. Use a hub firewall/NVA with UDRs, Virtual WAN or Transit Gateway.

? A storage account must be reachable only from your VNet through a private IP. What do you create?
- A service endpoint
* A private endpoint with a private DNS zone, and disable public network access
- A NAT gateway
- A VPN gateway
> Private endpoints give the resource a private IP in your VNet; DNS must resolve to it.

? Fifty VPCs in one region need any-to-any connectivity with segmentation between prod and non-prod. What fits best?
- Full-mesh VPC peering
* Transit Gateway with separate route tables
- Internet gateways and public IPs
- One giant VPC
> Transit Gateway scales hub-and-spoke routing, and route tables provide segmentation.
```

## Go deeper

- [Hub-spoke network topology in Azure](https://learn.microsoft.com/azure/architecture/networking/architecture/hub-spoke)
- [AWS Transit Gateway](https://docs.aws.amazon.com/vpc/latest/tgw/what-is-transit-gateway.html)
- [Azure Private Endpoint DNS](https://learn.microsoft.com/azure/private-link/private-endpoint-dns)

---
day: 14
title: Hybrid connectivity and DNS
summary: Site-to-site VPN, Direct Connect and ExpressRoute, plus Route 53, Azure DNS and hybrid name resolution.
time: 2.5 h
aws: [Site-to-Site VPN, Direct Connect, Route 53, Route 53 Resolver]
azure: [VPN Gateway, ExpressRoute, Azure DNS, Private DNS zones, DNS Private Resolver]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Almost every enterprise design includes on-premises systems. You must pick the right link for bandwidth, latency, encryption and resilience, and make DNS work in both directions.

## Key concepts

| Need | AWS | Azure |
|---|---|---|
| Encrypted tunnel over internet | Site-to-Site VPN (2 tunnels per connection) to VGW or TGW | VPN Gateway (active-active, zone-redundant SKUs) |
| Private dedicated circuit | Direct Connect (dedicated or hosted) | ExpressRoute (provider or Direct) |
| Encrypt the private circuit | MACsec, or VPN over DX | MACsec (ExpressRoute Direct), or VPN over ExpressRoute |
| Multi-region over the circuit | Direct Connect gateway | ExpressRoute Global Reach / premium add-on |
| Remote users | Client VPN | Point-to-site VPN |
| Public DNS | Route 53 hosted zones | Azure DNS zones |
| Private DNS | Route 53 private hosted zones | Private DNS zones |
| Hybrid DNS forwarding | Route 53 Resolver inbound/outbound endpoints + rules | DNS Private Resolver inbound/outbound endpoints + forwarding rulesets |

- **Route 53 routing policies:** simple, weighted, latency, failover (with health checks), geolocation, geoproximity, multivalue, IP-based. Azure equivalents live mostly in **Traffic Manager** (priority, weighted, performance, geographic) and Front Door.
- **Resilience for circuits:** two connections at two locations (AWS "maximum resiliency" model; ExpressRoute circuits already have two links, add a second circuit at another peering location for site resilience). A VPN as backup to a private circuit is the classic low-cost pattern.

## Architect's lens

- **Bandwidth vs time to deliver:** VPN is minutes to set up but limited to a few Gbps per tunnel and rides the internet; private circuits take weeks to provision but give consistent latency and up to 100 Gbps.
- Private circuits are **not encrypted by default**. If compliance says "encrypt all traffic in transit", add MACsec or IPsec.
- **Hybrid DNS rule of thumb:** on-prem forwards cloud zones to the cloud inbound resolver endpoint; cloud forwards on-prem zones to on-prem DNS via outbound endpoints/rules.
- **Exam trap:** "consistent network performance, large data transfer, private" → Direct Connect / ExpressRoute. "Quick, encrypted, low cost" → VPN.

## Hands-on lab

1. Route 53 failover (if you own a domain; otherwise read along):
   ```bash
   aws route53 create-health-check --caller-reference day14-$(date +%s) \
     --health-check-config Type=HTTPS,FullyQualifiedDomainName=primary.example.com,Port=443,ResourcePath=/healthz
   ```
   Then create two records with routing policy **Failover** (primary with the health check, secondary pointing to a static S3 site).
2. Azure private DNS for a VNet:
   ```bash
   az group create -n rg-day14 -l australiaeast
   az network vnet create -g rg-day14 -n vnet-day14 --address-prefixes 10.30.0.0/16 --subnet-name default --subnet-prefixes 10.30.1.0/24
   az network private-dns zone create -g rg-day14 -n corp.internal
   az network private-dns link vnet create -g rg-day14 -z corp.internal -n link-day14 -v vnet-day14 -e true
   az network private-dns record-set a add-record -g rg-day14 -z corp.internal -n app -a 10.30.1.10
   az network private-dns record-set list -g rg-day14 -z corp.internal -o table
   ```
3. Design exercise: sketch a hybrid design for a company in Sydney with a data centre in Parramatta, AWS in `ap-southeast-2` and Azure in `australiaeast`. Show circuits, backup VPNs and DNS forwarding in both directions.
4. Cleanup: delete the health check and records; `az group delete -n rg-day14 --yes`.

## Check yourself

```quiz
? A company needs private connectivity to Azure with predictable latency and 10 Gbps. Which fits?
- Point-to-site VPN
- Site-to-site VPN
* ExpressRoute
- Azure Front Door
> ExpressRoute provides private, high-bandwidth connections that don't traverse the public internet.

? On-premises servers must resolve names in an AWS Route 53 private hosted zone. What do you configure?
* A Route 53 Resolver inbound endpoint and conditional forwarding from on-prem DNS
- A public hosted zone
- An outbound endpoint only
- VPC peering
> Inbound endpoints receive queries from on-prem; outbound endpoints and rules send queries to on-prem.

? Is traffic over AWS Direct Connect encrypted by default?
- Yes, always with IPsec
* No; add MACsec on supported connections or run a VPN over it
- Yes, with TLS
- Only on hosted connections
> Direct Connect is private, not encrypted. Compliance requirements often need MACsec or IPsec on top.
```

## Go deeper

- [Route 53 routing policies](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy.html)
- [ExpressRoute overview](https://learn.microsoft.com/azure/expressroute/expressroute-introduction)
- [Azure DNS Private Resolver](https://learn.microsoft.com/azure/dns/dns-private-resolver-overview)

---
day: 15
title: Load balancing and global traffic
summary: ALB, NLB, CloudFront and Global Accelerator versus Load Balancer, Application Gateway, Front Door and Traffic Manager.
time: 2.5 h
aws: [ALB, NLB, Gateway Load Balancer, CloudFront, Global Accelerator]
azure: [Azure Load Balancer, Application Gateway, Front Door, Traffic Manager]
exams: [SAA-C03, AZ-305]
---

## Why it matters

Picking the right load balancer is a classic exam question and a classic real-world mistake. The answer depends on four things: layer (L4 or L7), scope (regional or global), protocol, and whether you need a WAF.

## Key concepts

| | Regional L7 (HTTP) | Regional L4 (TCP/UDP) | Global L7 + CDN | Global L4 / anycast | DNS-based global |
|---|---|---|---|---|---|
| **AWS** | Application Load Balancer | Network Load Balancer | CloudFront | Global Accelerator | Route 53 policies |
| **Azure** | Application Gateway (WAF v2) | Azure Load Balancer (Standard) | Front Door (Standard/Premium) | Cross-region Load Balancer | Traffic Manager |

- **ALB / Application Gateway:** path and host routing, TLS termination, WebSockets, authentication (ALB with Cognito/OIDC), WAF.
- **NLB / Azure Load Balancer:** millions of requests per second, static IPs (NLB Elastic IPs), preserves client IP, any TCP/UDP port, very low latency.
- **CloudFront / Front Door:** edge caching, TLS at the edge, WAF, origin failover, private origins.
- **Global Accelerator:** two static anycast IPs that route over the AWS backbone to the healthiest regional endpoint; good for non-HTTP or when clients need fixed IPs.
- **Traffic Manager:** DNS-level, so failover speed depends on TTLs and client caching.
- **Gateway Load Balancer (AWS) / Gateway Load Balancer SKU (Azure):** insert third-party firewalls transparently.
- Azure's **Basic** Load Balancer and Basic public IPs were retired in September 2025. Use Standard SKUs.

## Decision guide

1. Is it HTTP(S) and do users come from many countries? → **CloudFront** or **Front Door** in front of a regional L7 load balancer.
2. HTTP within one region, need path routing or WAF? → **ALB** / **Application Gateway**.
3. TCP/UDP, extreme throughput, static IPs or client-IP preservation? → **NLB** / **Azure Load Balancer**.
4. Non-HTTP and global with fast failover? → **Global Accelerator** / **cross-region Load Balancer**.
5. Just need DNS-level failover between regions? → **Route 53 failover** / **Traffic Manager**.

## Hands-on lab

1. AWS: create an ALB with two target groups and a path rule (console wizard is quickest). Put two small instances or Lambda functions behind it, one for `/api/*` and one default. Test both paths with `curl`.
2. Azure: deploy Front Door in front of two App Service web apps in different regions:
   ```bash
   az group create -n rg-day15 -l australiaeast
   az appservice plan create -g rg-day15 -n plan-aue --sku B1 --is-linux -l australiaeast
   az appservice plan create -g rg-day15 -n plan-sea --sku B1 --is-linux -l southeastasia
   az webapp create -g rg-day15 -p plan-aue -n app-aue-$RANDOM --runtime "NODE:22-lts"
   az webapp create -g rg-day15 -p plan-sea -n app-sea-$RANDOM --runtime "NODE:22-lts"
   az afd profile create -g rg-day15 --profile-name afd-day15 --sku Standard_AzureFrontDoor
   ```
   Then in the portal, add an endpoint, an origin group with both apps (priority 1 and 2) and a route. Stop the primary app and watch traffic fail over.
3. Cleanup: delete the ALB, target groups and instances; `az group delete -n rg-day15 --yes`.

## Check yourself

```quiz
? A gaming company needs UDP load balancing with static IP addresses in one region. Which AWS option?
- Application Load Balancer
* Network Load Balancer
- CloudFront
- Route 53 weighted records
> NLB handles TCP/UDP at L4 and supports static Elastic IPs per AZ.

? A global web app needs edge caching, WAF and automatic failover between two Azure regions. Which service?
- Traffic Manager
- Application Gateway
* Azure Front Door
- Azure Load Balancer
> Front Door is a global L7 entry point with CDN, WAF and health-probe-based origin failover.

? Why can DNS-based failover (Traffic Manager or Route 53) be slower than Front Door or Global Accelerator failover?
* Clients and resolvers cache DNS answers until the TTL expires
- DNS cannot run health checks
- DNS only works for IPv6
- DNS failover requires manual action
> Anycast entry points switch backends immediately; DNS changes wait for cached answers to expire.
```

## Go deeper

- [Elastic Load Balancing](https://docs.aws.amazon.com/elasticloadbalancing/latest/userguide/what-is-load-balancing.html)
- [Azure load-balancing options](https://learn.microsoft.com/azure/architecture/guide/technology-choices/load-balancing-overview)
- [Azure Front Door](https://learn.microsoft.com/azure/frontdoor/front-door-overview)
