# Lessons Learned

## What worked well

### Security group chaining by SG ID
Referencing source security group IDs (not IP ranges) meant the rules kept
working as the Auto Scaling Group launched and terminated instances with
different IPs. Set it once, never touch it again.

### Reading the RDS endpoint from a file
Instead of hardcoding the database host, the CloudFormation bootstrap writes
the RDS endpoint to `/home/ec2-user/dbserver.endpoint`, and the app reads it at
startup. New instances automatically know where the database is.

### `/health` endpoint for the ALB
A trivial endpoint returning `{"status": "ok"}` lets the ALB distinguish
healthy from broken instances. Without it, the ALB can't tell if Flask is
actually running.

### Parameterized SQL from the start
Every query uses `%s` placeholders. No string formatting, no injection risk.

---

## What didn't work the first time

### SQL injection in the original code
The starting code built queries with f-strings:
```python
query = f"SELECT * FROM phonebook WHERE name LIKE '%{keyword}%'"  # BAD
```
A search for `'; DROP TABLE phonebook; --` would have been catastrophic.

**Fix:** Parameterized queries:
```python
cursor.execute("SELECT * FROM phonebook WHERE name LIKE %s", ("%" + keyword + "%",))
```

### Database unreachable from web tier
First deploy: app loaded but every DB operation timed out. The RDS security
group didn't allow the web instances.

**Fix:** Added inbound rule on DB SG: allow 3306 from Web SG.

### Instances cycling (launch → unhealthy → terminate → repeat)
The ASG kept launching instances that the ALB marked unhealthy, then
terminating them. Cause: the `/health` endpoint didn't exist yet, so health
checks always failed.

**Fix:** Added `/health` route returning 200.

### Hardcoded DB password
The starting code had the database password hardcoded in source.

**Fix:** Moved to environment variables, and in the CFN template, to SSM
parameters (`SecureString`).

### Port 80 permission denied
Flask on port 80 needs root. Running as ec2-user failed.

**Fix:** In the lab, UserData runs as root. In production, use gunicorn behind
nginx, or run Flask on 8080 and have the ALB target 8080.

---

## What I'd do differently

### Private subnets for web + DB tiers
Currently the instances have public IPs. In a hardened setup:
- Web instances live in **private subnets** (no public IP)
- Only the ALB is in public subnets
- A **NAT Gateway** lets private instances reach the internet for updates
- Nobody can SSH directly to a web instance — use **SSM Session Manager**

### RDS Multi-AZ
For real resilience, enable RDS Multi-AZ. AWS keeps a synchronous standby in
another AZ and fails over automatically if the primary dies.

### Secrets Manager for credentials
SSM SecureString is good; Secrets Manager is better — it can **rotate** the DB
password automatically on a schedule.

### Connection pooling
The app opens a new MySQL connection per request. Under load, that's slow.
A connection pool (e.g. SQLAlchemy's pool, or `DBUtils`) reuses connections.

### Gunicorn + systemd
`app.run()` is the dev server. Production should use:
```
gunicorn -w 4 -b 0.0.0.0:80 app:app
```
managed by a systemd unit that restarts on failure.

### Database migrations
Right now `init_phonebook_db()` runs `CREATE TABLE IF NOT EXISTS` on startup.
For schema changes over time, use a migration tool (Alembic, Flyway).

---

## Surprises

### RDS provisioning is slow
10-15 minutes for a db.t3.micro. The first time, I thought the stack had hung.
It hadn't — RDS just takes that long.

### The ALB health check interval matters
Default health check is every 30 seconds, with a threshold of consecutive
checks. A freshly launched instance can take 2-3 minutes to show as healthy.
Patience during scaling events.

### Security groups are stateful
If an inbound rule allows a connection, the return traffic is automatically
allowed — you don't need a matching outbound rule. (Network ACLs, by contrast,
are stateless and need both directions.)

### Connection draining is automatic
When the ASG terminates an instance, the ALB "drains" it first — stops sending
new requests but lets in-flight requests finish. Users mid-request don't get
cut off.

---

## Skills practiced

- [x] Flask CRUD application
- [x] MySQL integration via Flask-MySQL
- [x] Parameterized SQL queries (injection prevention)
- [x] AWS RDS (managed MySQL)
- [x] Application Load Balancer
- [x] Auto Scaling Group + Launch Template
- [x] Three-tier security group design
- [x] CloudFormation multi-resource template
- [x] Health check endpoints
- [x] Stateless application design
- [x] RDS endpoint discovery pattern
- [x] Environment-based configuration
