# Security Groups — The Firewall Chain

## The principle: each tier trusts only its neighbor

```mermaid
graph LR
    NET[Internet<br/>0.0.0.0/0]
    ALBSG[ALB Security Group]
    WEBSG[Web Security Group]
    DBSG[DB Security Group]

    NET -->|"TCP 80"| ALBSG
    ALBSG -->|"TCP 80"| WEBSG
    WEBSG -->|"TCP 3306"| DBSG

    classDef sg fill:#e8f4f8,stroke:#0d597f,stroke-width:2px
    class ALBSG,WEBSG,DBSG sg
```

## Rule details

### ALB Security Group
```
Inbound:
  - TCP 80 from 0.0.0.0/0   (HTTP from anyone)
  - TCP 443 from 0.0.0.0/0  (HTTPS, if TLS configured)
Outbound:
  - All (to forward to web tier)
```
The ALB is the only thing exposed to the internet.

### Web Security Group
```
Inbound:
  - TCP 80 from ALB-SG       (NOT from 0.0.0.0/0!)
  - TCP 22 from admin-IP     (SSH for maintenance, your IP only)
Outbound:
  - All (to reach RDS and the internet for updates)
```
Critical: inbound 80 references the **ALB security group ID**, not a CIDR.
This means only the load balancer can reach the web instances — you can't
hit an instance directly even if you know its IP.

### DB Security Group
```
Inbound:
  - TCP 3306 from Web-SG     (only the web tier)
Outbound:
  - All
```
The database accepts connections **only** from the web instances. Even with
the RDS endpoint and credentials, an attacker on the internet cannot connect.

## Why reference SG IDs, not IP ranges?

```
# BAD — breaks when instances change IP
Web SG inbound: TCP 80 from 10.0.1.0/24

# GOOD — follows instances automatically
Web SG inbound: TCP 80 from sg-alb12345
```

In an Auto Scaling Group, instances come and go with different IPs. If you
allowed traffic by IP range, you'd have to update rules constantly. By
referencing the **source security group**, AWS automatically applies the rule
to whatever instances are currently in that group.

## Defense in depth

The security group chain is one layer. A hardened production setup adds:

| Layer | Control |
|-------|---------|
| **Network ACLs** | Subnet-level stateless filtering (belt-and-suspenders) |
| **Private subnets** | Web + DB tiers have no public IP at all |
| **NAT Gateway** | Private instances reach internet for updates, but can't be reached |
| **WAF** | Application-layer filtering on the ALB (SQLi, XSS patterns) |
| **RDS encryption** | Data encrypted at rest and in transit |
| **Secrets Manager** | DB credentials rotated automatically |

For this learning project, the three-SG chain is the core concept. The rest
are production add-ons.

## Testing the isolation

From a web instance (should work):
```bash
mysql -h <rds-endpoint> -u admin -p
# Connects — web tier is allowed
```

From your laptop (should fail):
```bash
mysql -h <rds-endpoint> -u admin -p
# Times out — your IP is not in the DB security group
```

That timeout is the security group doing its job.
