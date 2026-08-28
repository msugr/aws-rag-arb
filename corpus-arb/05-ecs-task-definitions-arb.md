# ECS Task Definitions

A **task definition** is a JSON blueprint that describes how to run one or
more containers together as a unit. It is not a running thing — it is a
template. Registering a task definition creates a new immutable revision
(task-definition-family:revision-number, e.g. `my-service-arb:7`); it does
not overwrite the previous revision, which is why rolling back a bad
deployment in ECS is usually just pointing the service back at the previous
revision number rather than rebuilding anything.

A task definition specifies, among other things:

- One or more **container definitions**: image URI, CPU and memory limits,
  port mappings, environment variables, and log configuration.
- The **task role**: an IAM role assumed by the containers inside the task,
  used for calling other AWS services (e.g., reading from S3, writing to
  DynamoDB). This is distinct from the **task execution role**, which is
  used by the ECS agent itself before the containers start — to pull the
  container image from ECR and to write to CloudWatch Logs, not by
  application code. Confusing these two roles is a frequent cause of "the
  task won't even start" versus "the task starts but the app inside it gets
  AccessDenied" — the first is almost always a missing or misscoped
  execution role, the second an under-scoped task role.
- Total task-level CPU and memory (required for the Fargate launch type;
  optional, and enforced differently, for the EC2 launch type).
- **Network mode**: `awsvpc` gives each task its own elastic network
  interface and private IP address inside the VPC, which is required for
  Fargate and lets each task have its own security group. `bridge` mode
  (EC2 launch type only) shares the host's network stack across tasks using
  Docker's default bridging, which does not support per-task security
  groups.

A **service** is what keeps a desired number of copies of a task definition
running. If a task exits — crashes, or fails a health check — the service
scheduler launches a replacement to maintain the desired count. A standalone
`RunTask` call, by contrast, launches a task with no such supervision; if it
exits, nothing restarts it. Long-running applications should be run as
services; one-off or scheduled jobs should be run as standalone tasks or
through EventBridge Scheduler + RunTask, not as a service with desired count
set to a fixed small number.
