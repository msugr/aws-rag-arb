# IAM Policy Evaluation Logic

When a principal (an IAM user or role) makes a request to an AWS service, AWS
does not read a single policy and stop. It gathers every policy that could
apply to the request — identity-based policies attached to the principal,
resource-based policies attached to the target resource, permissions
boundaries, session policies, and, at the organization level, service
control policies (SCPs) — and evaluates them together to produce one of two
outcomes: Allow or Deny.

The default is Deny. Every request in AWS starts as an implicit deny unless
something explicitly allows it. This is called the "default deny" principle.

The evaluation order, for a request within a single account, is:

1. Check for an explicit Deny in any applicable policy (identity-based,
   resource-based, permissions boundary, session policy, or SCP). If one
   exists, the request is denied immediately and no further checks matter.
   An explicit Deny always wins over an explicit Allow.
2. If no explicit Deny is found, check whether an SCP allows the action. If
   the account is not part of an AWS Organization, this step is skipped.
3. Check whether a permissions boundary (if attached to the principal)
   allows the action. A permissions boundary does not grant permissions by
   itself — it only sets the ceiling of what the identity-based policy is
   allowed to grant.
4. Check whether the identity-based policy or the resource-based policy
   grants an explicit Allow.
5. If at least one applicable policy grants an explicit Allow, and nothing
   issued an explicit Deny, the final decision is Allow. Otherwise, Deny.

A common point of confusion: permissions boundaries and SCPs both narrow
what an identity can do, but neither one grants permission on its own. An
identity-based policy must still explicitly allow the action. The
permissions boundary and the SCP only remove permissions that the
identity-based policy would otherwise grant — they compute an intersection,
not a union.

Resource-based policies are different: for many AWS services, an explicit
Allow in a resource-based policy is sufficient on its own, even if the
requester has no identity-based policy allowing the action, as long as the
resource-based policy names that specific principal. S3 bucket policies
work this way. IAM role trust policies and AWS KMS key policies are
exceptions — for those two, an explicit Allow is always required.
