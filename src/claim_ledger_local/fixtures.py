from __future__ import annotations

import json
import random
from pathlib import Path

from .models import AgentRole, Claim, project_root


VENDORS = [
    "vendor:stripe",
    "vendor:aws",
    "vendor:figma",
    "vendor:notion",
    "vendor:github",
    "vendor:datadog",
    "vendor:linear",
    "vendor:zoom",
    "vendor:slack",
    "vendor:openmeter",
]
PREDICATES = [
    "cleared_for_reason",
    "requires_receipt",
    "renewal_window",
    "owner_confirmed",
    "coding_hint",
    "policy_exception",
]
TENANTS = ["tenant-a", "tenant-b", "tenant-c"]


def generate_demo(force: bool = False) -> dict[str, Path]:
    root = project_root()
    data = root / "data"
    if data.exists() and not force:
        return {"claims": data / "claims.jsonl", "manifest": data / "manifest.json"}
    data.mkdir(exist_ok=True)
    rng = random.Random(25031)
    claims: list[Claim] = []
    counter = 0
    for tenant in TENANTS:
        for vendor in VENDORS:
            for idx, predicate in enumerate(PREDICATES):
                role = [AgentRole.audit, AgentRole.review, AgentRole.assistant, AgentRole.risk][idx % 4]
                confidence = round(0.62 + (idx * 0.045) + rng.random() * 0.12, 3)
                if vendor == "vendor:stripe" and predicate == "cleared_for_reason":
                    confidence = 0.94
                object_value = {
                    "cleared_for_reason": "annual SaaS prepayment approved by budget owner",
                    "requires_receipt": "receipt required above local policy threshold",
                    "renewal_window": "renews in the final week of the quarter",
                    "owner_confirmed": "department owner confirmed recurring business use",
                    "coding_hint": "book to software subscriptions operating expense",
                    "policy_exception": "allowed only with finance approver note",
                }[predicate]
                visible = [AgentRole.audit, AgentRole.review, AgentRole.risk]
                if predicate == "requires_receipt":
                    visible.append(AgentRole.assistant)
                claims.append(
                    Claim(
                        claim_id=f"claim-{counter:05d}",
                        tenant_id=tenant,
                        agent_id=role,
                        subject=vendor,
                        predicate=predicate,
                        object_value=object_value,
                        evidence=f"msg:{tenant}:{vendor.split(':')[1]}:{idx}",
                        confidence=confidence,
                        ttl_hours=72 + idx * 12,
                        visible_to=visible,
                        created_hour=idx * 3 + len(claims) % 7,
                    )
                )
                counter += 1
        for extra in range(120):
            vendor = VENDORS[extra % len(VENDORS)]
            predicate = PREDICATES[(extra * 3) % len(PREDICATES)]
            claims.append(
                Claim(
                    claim_id=f"claim-{counter:05d}",
                    tenant_id=tenant,
                    agent_id=[AgentRole.audit, AgentRole.review, AgentRole.assistant][extra % 3],
                    subject=vendor,
                    predicate=predicate,
                    object_value=f"synthetic memory detail {extra} for {vendor}",
                    evidence=f"msg:{tenant}:bulk:{extra}",
                    confidence=round(0.48 + rng.random() * 0.44, 3),
                    ttl_hours=48 + extra % 80,
                    visible_to=[AgentRole.audit, AgentRole.review, AgentRole.risk],
                    created_hour=extra % 48,
                )
            )
            counter += 1
    (data / "claims.jsonl").write_text("\n".join(json.dumps(c.model_dump()) for c in claims) + "\n")
    (data / "manifest.json").write_text(
        json.dumps(
            {"seed": 25031, "claims": len(claims), "tenants": TENANTS, "vendors": VENDORS},
            indent=2,
        )
    )
    return generate_demo(force=False)
