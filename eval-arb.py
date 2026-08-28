"""
eval-arb.py

A retrieval regression test, not a unit test. Each entry below is a
question I can grade myself (that's the point of picking a corpus you
know) paired with the source_file that SHOULD show up in the top-k
results. Run this after any change to chunking, the embedder, or the
fusion weights, to see whether the change helped or hurt.

This is NOT testing generation (the LLM step) — only retrieval: did the
right chunk get found at all. If retrieval doesn't find it, no prompt
engineering downstream can fix the answer.

Run with:
    python3 eval-arb.py
"""

from retrieve_arb import Retriever  # noqa — see note in retrieve-arb.py below

EVAL_SET = [
    {
        "question": "does an explicit deny in an SCP override an allow in an identity policy",
        "expected_source": "01-iam-policy-evaluation-arb.md",
    },
    {
        "question": "what temporary credentials does a role get and how long do they last",
        "expected_source": "02-iam-roles-vs-users-arb.md",
    },
    {
        "question": "what's the difference between a task role and a task execution role in ECS",
        "expected_source": "05-ecs-task-definitions-arb.md",
    },
    {
        "question": "why would my private subnet resources have no internet access even with a NAT gateway",
        "expected_source": "03-vpc-basics-arb.md",
    },
    {
        "question": "can I write a deny rule for a specific IP in a security group",
        "expected_source": "04-security-groups-vs-nacls-arb.md",
    },
    {
        "question": "when does it make sense to switch from Fargate to the EC2 launch type",
        "expected_source": "06-ecs-launch-types-arb.md",
    },
]


def main():
    retriever = Retriever()
    hits, total = 0, len(EVAL_SET)

    for case in EVAL_SET:
        results = retriever.search(case["question"], top_k=3)
        retrieved_sources = [r["source_file"] for r in results]
        is_hit = case["expected_source"] in retrieved_sources
        hits += is_hit

        status = "PASS" if is_hit else "FAIL"
        print(f"[{status}] {case['question']}")
        if not is_hit:
            print(f"         expected: {case['expected_source']}")
            print(f"         got:      {retrieved_sources}")

    print(f"\n{hits}/{total} passed ({hits/total:.0%})")


if __name__ == "__main__":
    main()
