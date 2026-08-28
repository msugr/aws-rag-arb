# IAM Users, Roles, and Policies: What Each One Actually Is

An IAM **user** is a permanent identity with long-lived credentials — a
password for console access, and/or an access key pair for programmatic
access. Users are meant for people or for legacy applications that cannot
assume a role. A user's credentials do not expire on their own; they must be
rotated manually or by policy. Because the credentials are long-lived,
leaked user access keys are one of the most common causes of AWS account
compromise.

An IAM **role** is not tied to a specific person or application. It is an
identity with a set of permissions that anyone or anything trusted to assume
it can use temporarily. When a principal assumes a role, AWS issues
temporary security credentials — an access key, secret key, and session
token — that expire, typically within one hour by default and up to twelve
hours maximum for most cases. Because the credentials expire automatically,
roles are the recommended way to grant access to EC2 instances, ECS tasks,
Lambda functions, and other AWS services, instead of embedding a user's
access keys inside application code or a container image.

Whether a role can be assumed is controlled by its **trust policy** (also
called a role trust policy), which is a resource-based policy attached to
the role itself. The trust policy specifies which principals — an AWS
account, an IAM user, an IAM role, a federated identity, or an AWS service
such as ecs-tasks.amazonaws.com — are permitted to call `sts:AssumeRole` (or
the service-specific equivalent) on that role. This is distinct from the
role's **permissions policy**, which specifies what the role is allowed to
do once assumed. A role that only has a permissions policy but no trust
policy allowing anyone to assume it is unusable.

A common architecture mistake: attaching an overly broad permissions policy
to an ECS task role because the trust policy is scoped narrowly (only
`ecs-tasks.amazonaws.com` can assume it) and the engineer assumes that
narrow trust makes broad permissions safe. It does not — anything running
inside that ECS task, including a compromised dependency, inherits whatever
the permissions policy grants for as long as the task runs.

**Policies** themselves are JSON documents. A policy is not "attached to an
action" — it is attached to a principal (identity-based) or to a resource
(resource-based), and each statement inside it names an Effect (Allow or
Deny), one or more Actions (e.g., `s3:GetObject`), one or more Resources
(specified by ARN), and optionally Conditions that must be true for the
statement to apply.
