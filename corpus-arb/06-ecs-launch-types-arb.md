# ECS Launch Types: Fargate vs. EC2

ECS runs containers, but it needs compute underneath them to actually
execute on, and there are two ways to supply that compute.

**Fargate** is serverless: you specify CPU and memory per task, and AWS
provisions and manages the underlying compute for you. You never see or
patch an underlying host. Billing is per-task, per-second, based on the
vCPU and memory you reserved for that task, regardless of whether the
container is idle. There is no way to SSH into the host, and no way to run
a privileged container, because there is no host you control — this
occasionally breaks tooling (certain security agents, some GPU workloads
prior to Fargate GPU support) that assumes host-level access.

The **EC2 launch type** runs tasks on EC2 instances that you provision
yourself and register into an ECS **cluster** as container instances, via
the ECS agent running on each instance. You are responsible for patching
the AMI, choosing the instance type, and managing an Auto Scaling group to
scale the fleet of instances up or down. In exchange, you get access to
instance types Fargate doesn't support (e.g., GPU instances for many
workloads, or very large memory-optimized instances), the ability to use
Spot Instances for the underlying compute at a steep discount, and the
ability to pack multiple tasks tightly onto a single instance, which can be
significantly cheaper per unit of compute than Fargate at scale — at the
cost of the operational work of managing the instance fleet yourself.

A frequent early-stage mistake is choosing EC2 launch type to save money
before the workload is large enough for the savings to outweigh the
operational overhead of managing an Auto Scaling group, patching AMIs, and
handling instance draining during deployments. Fargate is the reasonable
default for a service under continuous development; EC2 launch type
becomes worth the operational cost once task count and predictability are
both high enough that bin-packing savings clearly exceed the engineering
time spent managing the fleet.

Both launch types use the same task definitions, the same ECS service and
scheduler concepts, and the same integration with an Application Load
Balancer — the launch type only changes who manages the compute underneath,
not how the container orchestration itself works.
