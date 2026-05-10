# Three-Tier Architecture

## The classic web architecture

```mermaid
graph TB
    subgraph "Tier 1: Load Balancing"
        ALB[Application Load Balancer<br/>spans 2 Availability Zones]
    end

    subgraph "Tier 2: Compute (Auto Scaling Group)"
        EC2A[EC2 - AZ a<br/>Flask app]
        EC2B[EC2 - AZ b<br/>Flask app]
    end

    subgraph "Tier 3: Data"
        RDS[(RDS MySQL<br/>Multi-AZ optional)]
    end

    Internet[Internet] --> ALB
    ALB --> EC2A
    ALB --> EC2B
    EC2A --> RDS
    EC2B --> RDS

    classDef aws fill:#FF9900,stroke:#fff,color:#000
    class ALB,EC2A,EC2B,RDS aws
```

## Why three tiers?

| Tier | Responsibility | Why separate |
|------|---------------|--------------|
| **Load balancer** | Distribute traffic, health checks, TLS termination | Single entry point; can route to healthy instances only |
| **Compute** | Run the application code | Scale horizontally; replace without downtime |
| **Data** | Persist state | Managed, backed up, survives instance termination |

Separating them means each can scale, fail, and be replaced **independently**.
Kill a web instance — the ALB routes around it and the ASG launches a
replacement. The data is safe in RDS the whole time.

## Auto Scaling Group behavior

```mermaid
sequenceDiagram
    autonumber
    participant CW as CloudWatch
    participant ASG as Auto Scaling Group
    participant LT as Launch Template
    participant ALB as Load Balancer

    Note over CW: CPU > 70% for 5 min
    CW->>ASG: Scale-out alarm
    ASG->>LT: Launch new instance from template
    LT->>LT: Run UserData (install Flask, pull code)
    LT->>ALB: Register with target group
    ALB->>LT: Health check /health
    LT->>ALB: 200 OK
    Note over ALB: New instance now receives traffic

    Note over CW: CPU < 30% for 10 min
    CW->>ASG: Scale-in alarm
    ASG->>ALB: Deregister an instance
    ALB->>ALB: Drain connections (graceful)
    ASG->>ASG: Terminate the instance
```

## Multi-AZ for resilience

The ALB and ASG span **two Availability Zones** (separate physical data
centers within a region). If one AZ goes down:

- The ALB stops routing to the dead AZ
- The ASG launches replacement instances in the healthy AZ
- RDS (if Multi-AZ enabled) fails over to its standby

This is the difference between "my app went down" and "AWS lost a data center
and my users didn't notice."

## How a request flows

```mermaid
sequenceDiagram
    participant U as User
    participant ALB as Load Balancer
    participant EC2 as EC2 (one of N)
    participant RDS as RDS MySQL

    U->>ALB: GET / (search page)
    ALB->>ALB: Pick a healthy instance (round-robin)
    ALB->>EC2: Forward request
    EC2->>RDS: SELECT * FROM phonebook WHERE name LIKE %s
    RDS->>EC2: matching rows
    EC2->>EC2: render index.html
    EC2->>ALB: HTML response
    ALB->>U: HTTP 200 + HTML
```

The user never knows (or cares) which instance served them. That's the point —
**statelessness** makes instances interchangeable.

## Stateless application design

Because any request can hit any instance, the app must keep **zero local
state**:

| State | Where it lives | Why not local |
|-------|---------------|---------------|
| Contacts data | RDS | Must be shared across instances |
| Session (if any) | ElastiCache / DynamoDB | Local session = broken on instance swap |
| Uploaded files | S3 | Local disk = lost on instance termination |
| Logs | CloudWatch | Local logs = lost on termination |

This phonebook keeps all state in RDS, so it's fully stateless and scales
horizontally without issues.
