# 📇 Phonebook Application — Flask + AWS (ALB, Auto Scaling, RDS)

> **A CRUD phonebook web application in Flask, backed by MySQL on AWS RDS, deployed behind an Application Load Balancer with an Auto Scaling Group — the full production-style AWS web tier.**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![AWS RDS](https://img.shields.io/badge/AWS_RDS-MySQL-527FFF?style=flat-square&logo=amazonrds&logoColor=white)](https://aws.amazon.com/rds/)
[![Load Balancer](https://img.shields.io/badge/AWS_ALB-8C4FFF?style=flat-square&logo=awselasticloadbalancing&logoColor=white)](https://aws.amazon.com/elasticloadbalancing/)
[![CloudFormation](https://img.shields.io/badge/CloudFormation-IaC-FF4F8B?style=flat-square&logo=amazonaws&logoColor=white)](https://aws.amazon.com/cloudformation/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](https://opensource.org/licenses/MIT)

---

## 📖 Engineering Notes — MALI GIBB Informatik HF

This is the **production-tier** version of a Flask-on-AWS deployment. Where the
Roman Numerals project ran on a single EC2 instance, this project introduces
the real-world web architecture: a **load balancer** in front of an
**Auto Scaling Group** of EC2 instances, all reading from a **managed MySQL
database** (RDS).

This is the architecture you'd actually run a small-to-medium web app on. The
phonebook CRUD is just the vehicle — the learning is in the **multi-tier AWS
deployment** and the **CloudFormation template** that wires it all together.

### 🎯 Project Goals

- Build a full **CRUD** phonebook (Create, Read, Update, Delete contacts)
- Store data in **MySQL on AWS RDS** (managed, not self-hosted)
- Deploy the app across an **Auto Scaling Group** of EC2 instances
- Put an **Application Load Balancer** in front for traffic distribution
- Write a **single CloudFormation template** that builds the entire stack
- Use **parameterized SQL** to prevent injection

### 🛠️ What I Built

| Tier | Component | Technology |
|------|-----------|-----------|
| **Web** | Flask CRUD app | Python + Flask + Flask-MySQL |
| **Load balancing** | Application Load Balancer | AWS ALB |
| **Compute** | Auto Scaling Group of EC2 | AWS ASG + Launch Template |
| **Database** | Managed MySQL | AWS RDS |
| **Networking** | Security Groups (web tier + DB tier) | AWS VPC |
| **Infrastructure** | One template builds it all | CloudFormation |

### 🧠 Key Technical Learnings

- **Three-tier security groups** — ALB SG (allows 80 from anywhere) → Web SG (allows 80 only from ALB SG) → DB SG (allows 3306 only from Web SG). Each tier only talks to its neighbor.
- **Launch Template** — defines how each auto-scaled instance is configured (AMI, instance type, UserData). The ASG uses it to spin up identical instances.
- **RDS endpoint discovery** — the app doesn't hardcode the DB host; the CloudFormation bootstrap writes the RDS endpoint to a file the app reads at startup.
- **Parameterized SQL** — `cursor.execute("... WHERE name LIKE %s", (value,))` — never string-format SQL.
- **Health checks** — the ALB polls `/health` on each instance; unhealthy instances are removed from rotation automatically.
- **Statelessness** — because any request can hit any instance, the app keeps zero local state; all state lives in RDS.

### 🧩 Problems I Solved

| Problem | Root Cause | Solution |
|---------|-----------|----------|
| SQL injection risk in search | f-string SQL with user input | Switched to parameterized `%s` queries |
| App couldn't reach RDS | DB security group didn't allow web tier | Added rule: DB SG allows 3306 from Web SG only |
| Instances marked unhealthy by ALB | No `/health` endpoint | Added `/health` returning 200 |
| New instances had no DB endpoint | Hardcoded host doesn't scale | Bootstrap writes RDS endpoint to a file the app reads |
| DB password in plain text | Hardcoded in source | Moved to environment variables / SSM parameters |

---

## 🗂️ Repository Structure

```
flask-phonebook-aws-rds-loadbalancer/
│
├── 📁 app/
│   ├── app.py                    ← Flask CRUD app (parameterized SQL)
│   ├── requirements.txt          ← Flask, Flask-MySQL, PyMySQL
│   └── templates/
│       ├── index.html            ← Search page
│       ├── add-update.html       ← Add / update form
│       └── delete.html           ← Delete form
│
├── 📁 cloudformation/
│   └── phonebook-stack.yaml      ← ALB + ASG + RDS + Security Groups
│
├── 📁 architecture/
│   ├── three-tier-architecture.md  ← The full AWS topology
│   └── security-groups.md          ← How the SG chain works
│
├── 📁 docs/
│   ├── deployment-guide.md
│   └── lessons-learned.md
│
├── 📁 screenshots/
│   └── README.md
│
├── 📄 .gitignore
├── 📄 LICENSE
└── 📄 README.md
```

---

## 🏗️ Three-Tier Architecture

```mermaid
graph TB
    U[User Browser]

    subgraph "AWS VPC"
        ALB[Application Load Balancer<br/>ALB Security Group: allow 80 from anywhere]

        subgraph "Auto Scaling Group"
            EC2A[EC2 Instance A<br/>Flask :80]
            EC2B[EC2 Instance B<br/>Flask :80]
        end

        RDS[(RDS MySQL<br/>DB Security Group:<br/>allow 3306 from Web SG only)]
    end

    U -->|HTTP :80| ALB
    ALB -->|distributes traffic| EC2A
    ALB -->|distributes traffic| EC2B
    EC2A -->|SQL :3306| RDS
    EC2B -->|SQL :3306| RDS

    classDef aws fill:#FF9900,stroke:#fff,color:#000
    class ALB,EC2A,EC2B,RDS aws
```

See [`architecture/three-tier-architecture.md`](./architecture/three-tier-architecture.md) for the full breakdown.

---

## ⚡ Quick Start

### Run locally (needs a local MySQL)

```bash
cd app
pip install -r requirements.txt

export DB_HOST=localhost
export DB_USER=root
export DB_PASS=your_password
export DB_NAME=phonebook

python app.py
# visit http://localhost:80  (may need sudo for port 80)
```

### Deploy on AWS

```bash
aws cloudformation create-stack \
  --stack-name phonebook \
  --template-body file://cloudformation/phonebook-stack.yaml \
  --parameters \
      ParameterKey=MyVPC,ParameterValue=vpc-xxxxx \
      ParameterKey=MyKeyPair,ParameterValue=YOUR_KEYPAIR \
      ParameterKey=Subnets,ParameterValue='subnet-aaa\,subnet-bbb' \
  --capabilities CAPABILITY_IAM
```

See [`docs/deployment-guide.md`](./docs/deployment-guide.md) for full details.

---

## 🛡️ Security Group Chain

The heart of the security design — each tier only accepts traffic from the
tier directly in front of it:

```mermaid
graph LR
    NET[Internet<br/>0.0.0.0/0] -->|80| ALBSG[ALB SG]
    ALBSG -->|80| WEBSG[Web SG]
    WEBSG -->|3306| DBSG[DB SG]

    classDef sg fill:#e8f4f8,stroke:#0d597f
    class ALBSG,WEBSG,DBSG sg
```

- **ALB SG**: inbound 80 from `0.0.0.0/0` (the public internet)
- **Web SG**: inbound 80 from **ALB SG only** (not the internet directly)
- **DB SG**: inbound 3306 from **Web SG only** (database never exposed)

This means even if someone knows the RDS endpoint, they can't connect — only
the web instances can reach the database.

See [`architecture/security-groups.md`](./architecture/security-groups.md).

---

## 📜 Course Context

- **Topic:** Multi-tier AWS web architecture with IaC
- **Programme:** HF Informatik (Plattformentwicklung) @ GIBB Bern
- **Workshop:** AWS + DevOps practical training

---

## 👤 Author

**MALI GIBB Informatik HF**
HF Informatik (Plattformentwicklung) @ GIBB Bern

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](./LICENSE) file for details.

---

> **Important note:** AI tools were used to support parts of the documentation and boilerplate, as is common in modern development workflows. All content has been reviewed, verified, and any unclear sections were worked through for full understanding.