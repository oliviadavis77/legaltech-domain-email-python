import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.infrai_client import InfraiClient
from src.matter_service import Matter, deliver_matter, onboard_domain, plan_matter_delivery


class DemoTransport:
    def __call__(self, request):
        import io
        import json
        path = request.full_url.split("?")[0]
        if path.endswith("/dns/domain/get"):
            data = {"zone_id": "demo-zone"}
        elif path.endswith("/email/domain/verify"):
            data = {"verification": {"status": "verified"}}
        else:
            data = {"message_id": "demo-message"}
        return type("Response", (), {"status": 200, "read": lambda self: json.dumps({"ok": True, "data": data, "error": None, "metadata": {}}).encode()})()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    matter = Matter("MAT-42", os.environ.get("MATTER_EMAIL", "client@example.com"), "2026-11-15", "settlement.pdf")
    client = InfraiClient(opener=None if args.live else DemoTransport(), key=os.environ.get("INFRAI_API_KEY", "demo-key"))
    records = [
        {"record_type": "TXT", "name": "@", "content": "v=spf1 include:infrai.cc ~all"},
        {"record_type": "CNAME", "name": "selector._domainkey", "content": "selector.dkim.infrai.cc"},
        {"record_type": "TXT", "name": "_dmarc", "content": "v=DMARC1; p=quarantine"},
    ]
    if args.live:
        status = onboard_domain(client, os.environ["SENDING_DOMAIN"], records)
        print("domain status:", status)
    print("delivery plan:", plan_matter_delivery(matter))
    if args.live:
        deliver_matter(client, matter)


if __name__ == "__main__":
    main()
