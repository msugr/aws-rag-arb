# Security Groups vs. Network ACLs

Both a security group (SG) and a network access control list (NACL) filter
traffic in a VPC, and both are commonly described as "firewalls," which is
exactly why they get confused with each other and why an embedding model
will often rank them as near-identical. Their actual behavior differs in
three important ways.

**Scope.** A security group is attached to individual resources — an ENI
(elastic network interface) on an EC2 instance, an ECS task, an RDS
instance, a Lambda function's VPC configuration, and so on. A NACL is
attached to an entire subnet and applies to every resource inside that
subnet automatically, with no per-resource attachment step.

**Statefulness.** A security group is stateful: if you allow inbound
traffic on a port, the corresponding outbound response traffic is
automatically allowed back out, regardless of the outbound rules. A NACL is
stateless: an allowed inbound request does not automatically allow the
matching outbound response — you must write separate inbound and outbound
rules, and forgetting the outbound rule for ephemeral return ports (roughly
1024–65535) is one of the most common NACL misconfigurations, since it
silently blocks responses while the request itself appears to succeed.

**Rule evaluation.** A security group only supports Allow rules; you cannot
write a Deny rule in a security group, and all applicable rules are
evaluated together — if any rule allows the traffic, it is allowed. A NACL
supports both Allow and Deny rules, and rules are evaluated in numeric
order (lowest number first); the first rule that matches the traffic wins,
and evaluation stops there, so rule ordering in a NACL matters in a way it
does not for security groups.

A resource inside a VPC is subject to both layers simultaneously and
independently: traffic must pass the NACL rules for the subnet *and* the
security group rules for the specific resource. A NACL Deny at the subnet
level blocks traffic even if the security group would have allowed it — the
two layers do not merge into a single decision the way IAM policies do;
each layer must independently permit the traffic.
