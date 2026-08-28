# VPC Basics: Subnets, Route Tables, and Internet Access

A VPC (virtual private cloud) is an isolated network you define inside an
AWS region, with an IP address range you choose (the CIDR block, e.g.
`10.0.0.0/16`). Nothing inside a VPC can reach the internet, and nothing on
the internet can reach into it, until you deliberately wire that path
together with three separate pieces: a subnet, a route table, and an
internet-facing gateway.

A **subnet** is a slice of the VPC's IP range pinned to exactly one
Availability Zone (AZ). A subnet by itself has no opinion about whether it
is "public" or "private" — that label is just a convention based on what
its route table points to. There is no subnet setting called "public."

A **route table** is a set of rules that says, for traffic leaving a
subnet, which destination CIDR ranges go to which target. Every VPC has an
implicit "local" route that lets all subnets in the VPC talk to each other
directly; you cannot remove it. A subnet is called "public" specifically
when its route table has an additional route sending `0.0.0.0/0` (all
non-local traffic) to an **internet gateway (IGW)** attached to the VPC. A
subnet is called "private" when it has no such route, or when its
`0.0.0.0/0` route points instead to a **NAT gateway**.

An **internet gateway** allows two-way traffic: resources in a public
subnet with a public IP address can both initiate connections outward and
receive connections initiated from outside.

A **NAT gateway** allows only one-way traffic: it lets resources in a
private subnet initiate outbound connections (for example, to download an
OS package or call an external API) using the NAT gateway's own public IP,
but nothing on the internet can initiate a connection inward through it. A
NAT gateway must itself live in a public subnet, and it is billed per hour
plus per gigabyte processed — a frequent and easily overlooked cost driver
in multi-AZ architectures, since AWS recommends one NAT gateway per AZ for
high availability, which multiplies the hourly charge.

A resource only gets a route to the internet gateway or NAT gateway if its
subnet's route table includes that route. Attaching an internet gateway to
the VPC does nothing by itself — the route must exist in the specific
subnet's route table, and the resource must also have a public IP address
(for the IGW path) and a security group / NACL that permits the traffic.
