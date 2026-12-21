"""Domain onboarding and the matter delivery decisions."""

from dataclasses import dataclass
from typing import Any

from .infrai_client import InfraiClient


@dataclass(frozen=True)
class Matter:
    matter_id: str
    client_email: str
    deadline: str
    signed_document_name: str | None = None


def onboard_domain(client: InfraiClient, domain: str, records: list[dict[str, Any]]) -> str:
    zone = client.dns_domain_get(domain)
    zone_id = zone["zone_id"]
    for index, record in enumerate(records):
        client.dns_record_upsert({"zone_id": zone_id, **record}, f"dns-{domain}-{index}")
    verification = client.verify_email_domain(domain)
    return verification["verification"]["status"]


def plan_matter_delivery(matter: Matter) -> list[str]:
    plan = ["matter-intake"]
    if matter.signed_document_name:
        plan.extend(["signed-document", "deadline-follow-up"])
    return plan


def deliver_matter(client: InfraiClient, matter: Matter) -> list[dict[str, Any]]:
    results = []
    plan = plan_matter_delivery(matter)
    results.append(client.send_email({
        "to": matter.client_email,
        "subject": f"Matter {matter.matter_id} intake received",
        "body": "Your matter intake is recorded.",
    }, f"{matter.matter_id}-intake"))
    if "signed-document" in plan:
        results.append(client.send_email({
            "to": matter.client_email,
            "subject": f"Signed document for matter {matter.matter_id}",
            "body": f"Your signed document is ready: {matter.signed_document_name}.",
        }, f"{matter.matter_id}-signed"))
        results.append(client.send_email({
            "to": matter.client_email,
            "subject": f"Deadline follow-up for matter {matter.matter_id}",
            "body": f"Please review the upcoming deadline on {matter.deadline}.",
        }, f"{matter.matter_id}-deadline"))
    return results
