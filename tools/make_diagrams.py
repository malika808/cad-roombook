"""Draw the architecture diagrams.  python3 tools/make_diagrams.py  ->  diagrams/*.svg (+ .png with rsvg-convert)"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from svgkit import Svg  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "diagrams")


def sis1():
    s = Svg(1540, 930, "SIS 1 — RoomBook on EC2 in a custom VPC (us-east-1)")
    s.node(25, 380, 120, 70, "Student", "web browser", "user", 1)
    s.group(170, 62, 850, 845, "AWS Cloud", "#374151")
    s.group(185, 92, 820, 800, "Region us-east-1", "#0e7490")
    s.group(205, 150, 615, 725, "VPC 10.0.0.0/16", "#7c4dbd", dash="0", fill="#fcfbff")
    s.node(440, 124, 160, 50, "Internet Gateway", "", "network", 2)
    s.group(222, 192, 288, 668, "Availability Zone a", "#6b7280")
    s.group(517, 192, 288, 668, "Availability Zone b", "#6b7280")
    s.group(236, 226, 260, 196, "Public subnet 10.0.0.0/24", "#2e8b3d", dash="0", fill="#f3fbf4")
    s.group(531, 226, 260, 196, "Public subnet 10.0.1.0/24", "#2e8b3d", dash="0", fill="#f3fbf4")
    s.node(300, 262, 430, 62, "Application Load Balancer", "HTTP :80 · health check /health · SG: 80/443 from internet", "network", 3)
    s.node(255, 356, 170, 52, "NAT Gateway", "outbound only", "network", 5)
    s.group(236, 440, 260, 405, "Private subnet 10.0.10.0/24", "#2f5bd3", dash="0", fill="#f4f7fe")
    s.group(531, 440, 260, 405, "Private subnet 10.0.11.0/24", "#2f5bd3", dash="0", fill="#f4f7fe")
    s.group(252, 478, 524, 222, "Auto Scaling group · min 2 / max 4 · target CPU 50 % · health check ELB", "#e07b00", size=12)
    s.node(282, 540, 180, 96, "EC2 t3.micro", "RoomBook (gunicorn :8080)\nno public IP, no SSH", "compute", 7)
    s.node(572, 540, 180, 96, "EC2 t3.micro", "RoomBook (gunicorn :8080)\nno public IP, no SSH", "compute")
    s.text(515, 680, "SG-app: 8080 only from SG-alb", size=11.5, anchor="middle", color="#7c4dbd")
    s.node(300, 742, 430, 56, "Gateway endpoints: S3 + DynamoDB", "free, added to both private route tables", "network", 9)
    s.badge(478, 431, 6); s.badge(478, 217, 4)
    s.node(842, 160, 150, 72, "IAM role", "instance profile\nSSM, later secret", "security", 10)
    s.node(842, 256, 150, 72, "Session Manager", "shell without SSH", "mgmt")
    s.node(842, 352, 150, 72, "CloudWatch Logs", "VPC flow logs\n(REJECT only)", "mgmt", 11)
    s.node(842, 448, 150, 72, "AWS Budgets", "10 $ / month\n50 % · 100 % · 80 % fc", "mgmt", 12)
    s.node(842, 544, 150, 72, "IAM baseline", "root MFA, admin user\nwith MFA, no keys", "security")
    s.node(842, 640, 150, 72, "CloudFormation", "network + app stacks", "mgmt", 8)
    s.node(25, 640, 120, 66, "GitHub", "public repo\n(app code)", "user")
    # arrows
    s.arrow([(145, 400), (165, 400), (165, 149), (440, 149)], "HTTP", lx=300, ly=143)
    s.arrow([(520, 174), (520, 262)])
    s.arrow([(400, 324), (372, 540)], ":8080", lx=430, ly=528)
    s.arrow([(630, 324), (662, 540)], ":8080", lx=700, ly=528)
    s.arrow([(320, 540), (320, 408)], dash="5 4")
    s.arrow([(425, 382), (470, 382), (470, 174)], dash="5 4")
    s.arrow([(752, 588), (812, 588), (812, 196), (842, 196)], "role", dash="5 4", lx=812, ly=420)
    s.arrow([(372, 636), (372, 742)], dash="5 4")
    s.legend(1040, 62, 480, [
        (1, "Students open the site in a browser. Only the load balancer is reachable from the internet."),
        (2, "Internet Gateway: the route 0.0.0.0/0 -> IGW is the only thing that makes a subnet public."),
        (3, "Application Load Balancer in both public subnets: one DNS name, spreads requests, checks /health and sends traffic only to healthy instances."),
        (4, "Public subnets (one per AZ): hold the ALB nodes and the NAT gateway, nothing else."),
        (5, "NAT gateway: lets private instances install packages and clone the code from GitHub, while nobody can connect to them from outside. One NAT to save ~33 $/month."),
        (6, "Private subnets (one per AZ): no route to the IGW, so the app servers cannot be reached directly."),
        (7, "Auto Scaling group across two AZs: keeps 2 healthy instances, adds up to 4 when CPU > 50 %, replaces failed ones. User data installs the app."),
        (8, "CloudFormation: the whole network and app come from templates, so they can be deleted and rebuilt in minutes."),
        (9, "S3 and DynamoDB gateway endpoints: free private path, no NAT data charges."),
        (10, "Instance role + Session Manager: AWS access and admin shell without keys or SSH."),
        (11, "VPC flow logs of rejected traffic: proof that the security groups block scans."),
        (12, "Baseline: root MFA, admin user with MFA, budget alert from day one."),
    ])
    return s


def sis2():
    s = Svg(1540, 820, "SIS 2 — Serverless booking API, static site and data layer")
    s.node(25, 330, 120, 70, "Student", "browser", "user", 1)
    s.group(170, 62, 860, 735, "AWS Cloud · us-east-1", "#374151")
    s.node(210, 120, 190, 76, "CloudFront", "HTTPS only · OAC\nsecurity headers", "network", 2)
    s.node(470, 120, 190, 76, "S3 site bucket", "private · BPA on\nversioning + lifecycle", "storage", 3)
    s.node(210, 330, 190, 76, "API Gateway", "HTTP API · CORS\nthrottle 10 rps", "integration", 4)
    s.node(470, 316, 200, 104, "Lambda api", "alias live -> version N\narm64 · X-Ray\nleast-privilege role", "compute", 5)
    s.group(410, 480, 600, 290, "Step Functions · BookingWorkflow", "#c2185b", fill="#fff9fc", size=12)
    s.text(1000, 755, "Standard workflow · execution name = bookingId (idempotent)", size=11.5, anchor="end", color="#c2185b")
    s.node(430, 530, 170, 80, "Validate", "Lambda validate_task\nRetry · Catch", "compute", 6)
    s.node(625, 530, 170, 80, "Reserve", "dynamodb:putItem\nattribute_not_exists", "database", 7)
    s.node(820, 530, 170, 80, "Publish", "events:putEvents\nBookingCreated", "integration", 8)
    s.node(430, 670, 170, 60, "Rejected (Fail)", "ValidationError", "security")
    s.node(625, 670, 170, 60, "AlreadyBooked (Fail)", "slot is taken", "security")
    s.node(820, 330, 190, 90, "DynamoDB Bookings", "PK roomId · SK slot\nGSI ByUser · PITR", "database", 9)
    s.node(820, 120, 190, 76, "EventBridge", "default bus ->\nPractice 5 consumer", "integration")
    s.node(25, 560, 120, 70, "CloudWatch", "logs 14 days\nX-Ray traces", "mgmt", 10)
    s.arrow([(145, 350), (180, 350), (180, 158), (210, 158)], "static files", lx=180, ly=250)
    s.arrow([(400, 158), (470, 158)], "OAC")
    s.arrow([(145, 380), (210, 380)], "JSON")
    s.arrow([(400, 368), (470, 368)])
    s.arrow([(670, 352), (820, 352)], "Query / GetItem", lx=745, ly=342)
    s.arrow([(570, 420), (570, 480)], "StartExecution", lx=640, ly=455)
    s.arrow([(600, 570), (625, 570)]); s.arrow([(795, 570), (820, 570)])
    s.arrow([(515, 610), (515, 670)], dash="5 4"); s.arrow([(710, 610), (710, 670)], dash="5 4")
    s.arrow([(710, 530), (710, 460), (880, 460), (880, 420)], "conditional write", lx=795, ly=454)
    s.arrow([(990, 570), (1018, 570), (1018, 158), (1010, 158)], "event", dash="5 4", lx=1018, ly=270)
    s.legend(1050, 62, 470, [
        (1, "The browser loads the page from CloudFront and calls the API with fetch()."),
        (2, "CloudFront: HTTPS, caching at the edge, the only way to read the site bucket."),
        (3, "Private S3 bucket (Practice 3): Block Public Access on, bucket policy allows only this distribution."),
        (4, "HTTP API: cheaper and simpler than REST API; CORS allows only our CloudFront domain; throttling protects the backend."),
        (5, "One Lambda for the small API. Read-only access to one table and StartExecution on one state machine. Alias 'live' makes rollback a one-line change."),
        (6, "Validate checks the request again (never trust the caller). ValidationError is caught and ends in Rejected."),
        (7, "Reserve writes the booking only if the slot is free. Double booking is impossible, no code needed."),
        (8, "Publish announces BookingCreated on EventBridge; the notification consumer is in Practice 5."),
        (9, "DynamoDB on-demand, keys designed from the access patterns, GSI ByUser for 'my bookings', point-in-time recovery for backups."),
        (10, "Logs with 14-day retention and X-Ray tracing on every function and the workflow."),
    ])
    return s


def p5():
    s = Svg(1500, 640, "Practice 5 — BookingCreated: EventBridge -> SQS -> idempotent consumer")
    s.node(25, 120, 190, 70, "Step Functions", "Publish step (SIS 2)", "integration", 1)
    s.node(25, 220, 190, 70, "ECS API", "PUBLISH_EVENTS=1 (SIS 3)", "compute")
    s.node(25, 320, 190, 70, "CLI put-events", "demo script", "user")
    s.node(285, 210, 200, 90, "EventBridge", "default bus · rule:\nsource roombook.*\ndetail-type BookingCreated", "integration", 2)
    s.node(285, 420, 200, 70, "Rule target DLQ", "retry 10 times / 1 hour", "integration", 3)
    s.node(560, 210, 210, 90, "SQS Notifications", "visibility 190 s\nlong polling 20 s\nmaxReceiveCount 5", "integration", 4)
    s.node(560, 420, 210, 70, "SQS DLQ", "14 days retention", "integration", 5)
    s.node(845, 200, 220, 110, "Lambda consumer", "batch 10 · window 5 s\nReportBatchItemFailures\nmax concurrency 2", "compute", 6)
    s.node(845, 420, 220, 70, "ProcessedEvents", "DynamoDB · key bookingId\nTTL 7 days", "database", 7)
    s.node(560, 540, 210, 66, "CloudWatch alarm", "DLQ depth > 0", "mgmt", 8)
    s.node(845, 540, 220, 66, "SNS -> e-mail", "AlertsTopic", "integration")
    for y in (155, 255, 355):
        s.arrow([(215, y), (250, y), (250, 255), (285, 255)])
    s.arrow([(485, 255), (560, 255)], "target")
    s.arrow([(385, 300), (385, 420)], "failed delivery", dash="5 4", lx=385, ly=365)
    s.arrow([(665, 300), (665, 420)], "after 5 receives", dash="5 4", lx=665, ly=365)
    s.arrow([(770, 255), (845, 255)], "poll")
    s.arrow([(955, 310), (955, 420)], "conditional put", lx=955, ly=370)
    s.arrow([(665, 490), (665, 540)], dash="5 4"); s.arrow([(770, 573), (845, 573)])
    s.legend(1090, 62, 395, [
        (1, "Producers publish one domain event; they do not know who listens."),
        (2, "EventBridge routes by content. New consumers = new rules, no producer change."),
        (3, "If EventBridge cannot deliver, the event lands in its own DLQ instead of being lost."),
        (4, "The queue buffers spikes and retries. Visibility >= 6 x timeout + window."),
        (5, "Messages that failed 5 times wait here 14 days for a fix and redrive."),
        (6, "Only failed messages return to the queue; concurrency cap protects downstream."),
        (7, "Dedup key = bookingId. A second delivery finds the key and is skipped."),
        (8, "Every async arrow has a DLQ and an alarm."),
    ], wrap=50)
    return s


def sis3():
    s = Svg(1560, 900, "SIS 3 — Containers + messaging, all from CloudFormation (5 stacks)")
    s.node(25, 360, 120, 70, "Student", "browser", "user", 1)
    s.group(170, 62, 900, 815, "AWS Cloud · us-east-1", "#374151")
    s.group(185, 95, 590, 600, "Stack roombook-<env>-network · VPC 10.0.0.0/16 (2 AZ)", "#7c4dbd", dash="0", fill="#fcfbff", size=12)
    s.group(200, 135, 560, 150, "Public subnets a / b", "#2e8b3d", dash="0", fill="#f3fbf4")
    s.node(225, 175, 300, 70, "Application Load Balancer", "HTTP :80 · target type ip", "network", 2)
    s.node(560, 175, 180, 70, "NAT Gateway", "image pulls, AWS APIs", "network")
    s.group(200, 305, 560, 370, "Private subnets a / b", "#2f5bd3", dash="0", fill="#f4f7fe")
    s.group(215, 340, 530, 210, "Stack <env>-app · ECS Fargate service (2 tasks)", "#e07b00", size=12)
    s.node(240, 385, 225, 120, "Task 1 (AZ a)", "RoomBook container\nimage :<commit SHA>\nexecution role + task role", "compute", 3)
    s.node(500, 385, 225, 120, "Task 2 (AZ b)", "same task definition\nlogs -> CloudWatch\n(14 days retention)", "compute")
    s.node(240, 580, 485, 70, "Gateway endpoints S3 + DynamoDB", "free path from private subnets", "network")
    s.node(800, 120, 250, 80, "ECR repository", "stack <env>-ecr · IMMUTABLE tags\nscan on push · lifecycle", "compute", 4)
    s.node(800, 250, 250, 90, "DynamoDB Bookings", "stack <env>-data\nPK roomId · SK slot · GSI ByUser\nPITR", "database", 5)
    s.group(790, 375, 270, 400, "Stack <env>-messaging", "#c2185b", fill="#fff9fc", size=12)
    s.node(805, 410, 240, 64, "EventBridge rule", "BookingCreated (+ target DLQ)", "integration", 6)
    s.node(805, 500, 240, 64, "SQS + DLQ", "maxReceiveCount 5 · DLQ 14 d", "integration")
    s.node(805, 590, 240, 72, "Lambda consumer", "idempotent: key bookingId\nProcessedEvents table", "compute", 7)
    s.node(805, 690, 240, 64, "Alarm -> SNS", "DLQ depth > 0", "mgmt")
    s.node(185, 730, 590, 120, "", "", "devops", 8)
    s.text(480, 760, "Git repository = the only source of truth", size=14, weight=700, anchor="middle")
    s.text(480, 785, "infra/*.yaml (cfn-lint) · scripts/sis3-deploy.sh · README with one deploy command", size=12, anchor="middle")
    s.text(480, 808, "ENV=prod and ENV=defence create two independent copies (no fixed resource names)", size=12, anchor="middle")
    s.text(480, 831, "No secrets in templates: tasks use IAM roles", size=12, anchor="middle")
    s.arrow([(145, 395), (175, 395), (175, 210), (225, 210)], "HTTP", lx=175, ly=300)
    s.arrow([(330, 245), (330, 385)], ":8080", lx=360, ly=300)
    s.arrow([(470, 245), (600, 385)])
    s.arrow([(725, 420), (780, 420), (780, 295), (800, 295)], "Query / PutItem", lx=790, ly=360)
    s.arrow([(725, 470), (790, 470), (790, 442), (805, 442)], "PutEvents", lx=760, ly=490)
    s.arrow([(925, 474), (925, 500)]); s.arrow([(925, 564), (925, 590)]); s.arrow([(1045, 532), (1056, 532), (1056, 722), (1045, 722)], dash="5 4")
    s.arrow([(650, 175), (650, 108), (785, 108), (785, 160), (800, 160)], "pull image", dash="5 4", lx=717, ly=104)
    s.legend(1085, 62, 460, [
        (1, "Users reach only the ALB."),
        (2, "The ALB sends traffic to task IPs in private subnets and checks /health."),
        (3, "Fargate tasks: no servers to patch. Two roles: execution role (pull, logs) and task role (DynamoDB, EventBridge, metrics). Bad releases roll back by themselves (circuit breaker)."),
        (4, "ECR with immutable commit-SHA tags: a tag always means the same code."),
        (5, "Data stack: the bookings table outlives app deployments."),
        (6, "Domain event BookingCreated, routed by EventBridge into a queue with a DLQ."),
        (7, "Idempotent consumer: the same event twice sends one confirmation."),
        (8, "Everything is code: 5 stacks linked by exports; a clean clone deploys a second copy without console clicks."),
    ])
    return s


def sis4():
    s = Svg(1560, 1000, "SIS 4 — Production discipline: pipeline, observability, cost")
    s.group(20, 62, 520, 330, "GitHub", "#3949ab")
    s.node(40, 105, 140, 64, "git push", "main branch", "user", 1)
    s.node(210, 105, 150, 64, "job test", "pytest · cfn-lint", "devops", 2)
    s.node(390, 105, 130, 64, "job deploy", "env production", "devops", 3)
    s.node(210, 240, 310, 120, "OIDC token -> STS", "AssumeRoleWithWebIdentity\nrole roombook-github-deploy\naud = sts.amazonaws.com\nsub = repo + environment:production", "security", 4)
    s.group(570, 62, 970, 735, "AWS · us-east-1", "#374151")
    s.node(600, 105, 200, 70, "ECR", "push :<commit SHA>", "compute", 5)
    s.node(840, 105, 230, 70, "CloudFormation", "change set via\nroombook-cfn-execution role", "mgmt", 6)
    s.node(1110, 105, 230, 70, "ECS service", "new revision · circuit\nbreaker rollback", "compute", 7)
    s.node(1370, 105, 150, 70, "Smoke test", "/api/info version", "devops")
    s.group(590, 230, 930, 260, "Signals", "#00838f", fill="#f7fcfd")
    s.node(610, 270, 210, 90, "Structured logs", "JSON · correlationId\nretention 14 days", "mgmt", 8)
    s.node(840, 270, 210, 90, "Custom metrics", "namespace RoomBook\ndimension Service only", "mgmt", 9)
    s.node(1070, 270, 210, 90, "X-Ray traces", "Lambda + Step Functions\nTracing: Active", "mgmt", 10)
    s.node(1300, 270, 200, 90, "AWS metrics", "ALB · ECS · Lambda · SQS", "mgmt")
    s.node(610, 390, 440, 80, "Logs Insights saved queries", "errors-by-type · p95-latency-by-route", "mgmt")
    s.node(1070, 390, 430, 80, "Dashboard", "alarm status · traffic · errors · latency · saturation", "mgmt", 11)
    s.node(610, 530, 300, 90, "Alarms on symptoms", "ALB 5xx · p95 latency\nDLQ depth · Lambda errors", "mgmt", 12)
    s.node(950, 530, 220, 90, "SNS topic", "e-mail to the owner", "integration")
    s.node(610, 670, 300, 90, "Budget + cost tags", "10 $/month · 50/100/80 %\nProject · Environment · Owner", "mgmt", 13)
    s.node(950, 670, 260, 90, "Cost estimate", "~83 $/month at 100k req\n79 $ fixed (NAT, ALB, Fargate)", "user", 14)
    s.arrow([(180, 137), (210, 137)]); s.arrow([(360, 137), (390, 137)])
    s.arrow([(455, 169), (455, 240)]); s.arrow([(520, 300), (560, 300), (560, 140), (600, 140)], "temp keys", lx=560, ly=230)
    s.arrow([(800, 140), (840, 140)]); s.arrow([(1070, 140), (1110, 140)]); s.arrow([(1340, 140), (1370, 140)])
    s.arrow([(1210, 175), (1210, 230)], dash="5 4")
    s.arrow([(760, 490), (760, 530)]); s.arrow([(910, 575), (950, 575)])
    s.legend(20, 410, 530, [
        (1, "Every push to main starts the pipeline; pull requests only run tests."),
        (2, "Tests and template lint run before any AWS access."),
        (3, "Deploy job runs only in the 'production' GitHub environment."),
        (4, "OIDC: no stored keys; 1-hour credentials for this repo and environment only."),
        (5, "Image tag = commit SHA in an immutable repo."),
        (6, "The template stays the single source of truth."),
        (7, "Failed health checks roll the service back automatically."),
        (8, "One JSON line per event; never print(event)."),
        (9, "Few dimensions keep metrics cheap."),
        (10, "Traces show where time goes across services."),
        (11, "One screen for the live demo, alarms on top."),
        (12, "Alarms on what users feel, sent by e-mail."),
        (13, "Budget alerts and tags make cost visible per environment."),
        (14, "Documented estimate, method from week 13."),
    ], wrap=78, line_h=16)
    return s


def p2():
    s = Svg(1300, 600, "Practice 2 — EC2, custom AMI, launch template, Auto Scaling, ALB (default VPC)")
    s.node(30, 120, 210, 90, "Step 1: EC2 builder", "Amazon Linux 2023\nuser data installs RoomBook", "compute", 1)
    s.node(300, 120, 190, 90, "Step 2: custom AMI", "OS + app + systemd\nservice baked in", "storage", 2)
    s.node(550, 120, 210, 90, "Launch template", "AMI · t3.micro · role\nSG · IMDSv2", "compute", 3)
    s.group(520, 260, 750, 300, "Default VPC · 2 public subnets in 2 AZs", "#7c4dbd")
    s.node(840, 120, 260, 90, "Application Load Balancer", "HTTP :80 -> target group :8080\nhealth check /health", "network", 4)
    s.group(560, 300, 560, 220, "Auto Scaling group · min 2 / max 4 · ELB health check · CPU 50 %", "#e07b00", size=12)
    s.node(590, 360, 220, 100, "Instance (AZ a)", "from launch template", "compute", 5)
    s.node(870, 360, 220, 100, "Instance (AZ b)", "replacement appears\nafter manual terminate", "compute", 6)
    s.node(30, 360, 210, 80, "Student", "http://ALB-DNS", "user")
    s.arrow([(240, 165), (300, 165)], "create-image"); s.arrow([(490, 165), (550, 165)])
    s.arrow([(655, 210), (655, 300)], "launches", lx=700, ly=260)
    s.arrow([(240, 400), (360, 400), (360, 240), (970, 240), (970, 210)], "HTTP", lx=300, ly=394)
    s.arrow([(900, 210), (700, 360)], dash="5 4"); s.arrow([(1040, 210), (980, 360)], dash="5 4")
    return s


def p7():
    s = Svg(1300, 420, "Practice 7 — GitHub Actions with OIDC deploys the SIS 3 ECS stack")
    steps = [("push to main", "commit abc123", "user"), ("test job", "pytest + cfn-lint", "devops"),
             ("OIDC -> STS", "AssumeRoleWith\nWebIdentity", "security"), ("build + push", "docker image\nECR :abc123", "compute"),
             ("CFN deploy", "ImageTag=abc123\n--role-arn cfn-execution", "mgmt"),
             ("ECS rolling update", "circuit breaker", "compute"), ("smoke test", "/api/info = abc123", "devops")]
    x = 20
    for i, (t, sub, c) in enumerate(steps):
        s.node(x, 150, 160, 100, t, sub, c, i + 1)
        if i:
            s.arrow([(x - 22, 200), (x, 200)])
        x += 182
    s.text(20, 330, "Trust policy: aud = sts.amazonaws.com, sub = repo:GITHUB_LOGIN/cad-roombook:environment:production"
           " (or the immutable owner@ID/repo@ID form).", size=13)
    s.text(20, 355, "Deploy role can only push to roombook-* ECR repos, run change sets on roombook-* stacks and pass one"
           " CloudFormation role. No access keys in GitHub.", size=13)
    return s


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in [("sis1-architecture", sis1), ("sis2-architecture", sis2), ("p5-messaging", p5),
                     ("sis3-architecture", sis3), ("sis4-production", sis4), ("p2-ec2-asg", p2), ("p7-pipeline", p7)]:
        path = os.path.join(OUT, name + ".svg")
        fn().save(path)
        subprocess.run(["rsvg-convert", "-z", "1.5", "-o", path[:-4] + ".png", path], check=True)
        print("wrote", name)
