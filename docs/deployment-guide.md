# Deployment Guide

## Prerequisites

- AWS account + AWS CLI configured
- An existing VPC with at least 2 subnets in different Availability Zones
- An existing EC2 KeyPair
- IAM permissions for EC2, RDS, ELB, Auto Scaling, CloudFormation

## Gather your parameters

```bash
# Find your VPC
aws ec2 describe-vpcs --query "Vpcs[*].[VpcId,IsDefault]" --output table

# Find subnets in that VPC
aws ec2 describe-subnets \
  --filters "Name=vpc-id,Values=vpc-xxxxx" \
  --query "Subnets[*].[SubnetId,AvailabilityZone]" --output table

# List your key pairs
aws ec2 describe-key-pairs --query "KeyPairs[*].KeyName" --output table
```

## Deploy

```bash
aws cloudformation create-stack \
  --stack-name phonebook \
  --template-body file://cloudformation/phonebook-stack.yaml \
  --parameters \
      ParameterKey=MyVPC,ParameterValue=vpc-xxxxx \
      ParameterKey=MyKeyPair,ParameterValue=YOUR_KEYPAIR \
      ParameterKey=Subnets,ParameterValue='subnet-aaaa\,subnet-bbbb' \
  --capabilities CAPABILITY_IAM \
  --region eu-central-1
```

Note the escaped comma `\,` in the Subnets list — required by the CLI.

## Monitor

```bash
# Stack status
aws cloudformation describe-stacks --stack-name phonebook \
  --query "Stacks[0].StackStatus"

# RDS takes the longest (~10-15 min). Be patient.
```

## Get the load balancer URL

```bash
aws cloudformation describe-stacks --stack-name phonebook \
  --query "Stacks[0].Outputs" --output table
```

Open the ALB DNS name in a browser.

## Important: RDS takes time

RDS instances take **10-15 minutes** to provision. The stack won't reach
`CREATE_COMPLETE` until RDS is ready. This is normal — grab a coffee.

## Troubleshooting

### ALB shows 502 Bad Gateway

The web instances aren't healthy yet. Check:

```bash
# Find the target group
aws elbv2 describe-target-groups --query "TargetGroups[*].TargetGroupArn"

# Check target health
aws elbv2 describe-target-health --target-group-arn <arn>
```

If targets are `unhealthy`, the `/health` endpoint isn't responding. SSH into
an instance and check the Flask app is running.

### App can't connect to RDS

```bash
# SSH into a web instance
ssh -i KEYPAIR.pem ec2-user@INSTANCE_IP

# Test DB connectivity
mysql -h <rds-endpoint> -u admin -p
```

If it times out, the DB security group isn't allowing the web tier. Check the
SG rules.

### Instances launching and terminating in a loop

The ASG launches an instance, the ALB health check fails, the ASG terminates
it, repeat. Cause: usually the app isn't starting. Check the UserData log:

```bash
sudo cat /var/log/cloud-init-output.log
```

## Clean up (avoid charges!)

```bash
aws cloudformation delete-stack --stack-name phonebook
```

RDS deletion takes several minutes. **RDS is the expensive part** (~$15/month
for db.t3.micro), so always tear down when done.

## Cost estimate

| Resource | Approximate monthly cost |
|----------|-------------------------|
| ALB | ~$16 (plus $0.008/LCU-hour) |
| 2× t2.micro EC2 | Free tier (12 months) then ~$17 |
| RDS db.t3.micro | Free tier (12 months) then ~$15 |
| **Total after free tier** | **~$48/month** |

For a demo: deploy, screenshot, tear down. Total cost: cents.
