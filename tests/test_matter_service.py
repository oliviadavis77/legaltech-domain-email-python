import json

from src.infrai_client import InfraiClient
from src.matter_service import Matter, deliver_matter, plan_matter_delivery


class Recorder:
    def __init__(self):
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        payload = {"message_id": f"message-{len(self.requests)}"}
        return type("Response", (), {"status": 200, "read": lambda self: json.dumps({"ok": True, "data": payload, "error": None, "metadata": {}}).encode()})()


def test_signed_document_gets_follow_up_and_typed_email_shape():
    matter = Matter("MAT-7", "client@example.com", "2026-12-01", "signed.pdf")
    recorder = Recorder()
    client = InfraiClient(key="test-key", opener=recorder)

    assert plan_matter_delivery(matter) == ["matter-intake", "signed-document", "deadline-follow-up"]
    deliver_matter(client, matter)

    assert len(recorder.requests) == 3
    body = json.loads(recorder.requests[1].data)
    assert set(body) == {"to", "subject", "body"}
    assert body["body"] == "Your signed document is ready: signed.pdf."
