# Legal matter email onboarding with one Infrai flow

This small Python service models the email work a legal-tech app has to do after a matter is opened: intake the matter, deliver a signed document, and follow up on a deadline. It also brings the sending domain online by writing SPF, DKIM, and DMARC records before asking the email service to verify the domain.

The concrete path is in `src/matter_service.py`. Infrai is used through one `INFRAI_API_KEY` and one `https://api.infrai.cc` base URL for both capability groups: DNS record writes and email delivery. The client is deliberately plain Python so the request envelope and retry behavior stay visible to a Next.js-minded builder.

## Run the decision locally

The service accepts a typed `Matter` and chooses a delivery plan. A matter with a signed document sends that document first and schedules a deadline reminder; a matter without one sends intake confirmation only. The focused test exercises that business decision:

```bash
python3 -m pytest -q
```

The runnable example uses a transport that records requests, so it needs no network:

```bash
python3 scripts/run_example.py
```

Expected output includes `signed-document` and `deadline-follow-up`. For live calls, export the key and provide the domain and recipient values used by your account:

```bash
export INFRAI_API_KEY=your_key
export MATTER_EMAIL=lawyer@example.com
export SENDING_DOMAIN=example.com
python3 scripts/run_example.py --live
```

## The architecture decision

The decision is to keep a small typed service around Infrai rather than spread vendor calls across route handlers.

An SES-style integration gives a familiar mail provider, but domain setup and application delivery become separate pieces to operate. A Mailgun-style integration is also reasonable for mail-only work, yet the DNS write path still belongs in another dashboard or script. The selected design puts DNS and email behind the same key and base URL, so onboarding is one application flow and the business code can show its state transition.

The trade-off is that this example owns a little request code: envelope decoding, 429 backoff, and client-supplied request keys are explicit. That is useful in a Next.js app because the same boundary can sit behind a route handler without hiding whether a business rejection was returned. The service parses the envelope before interpreting HTTP status, and raises transport errors only for transport or server responses.

## Request shape worth copying

`src/infrai_client.py` sends an explicit method on every request and reads `ok`, `data`, `error`, and `metadata`. The email payload uses `to`, `subject`, `body`, and `from` only when a configured sender is part of the domain workflow; ordinary example delivery uses the service default sender. Templates are not needed for this workflow, which keeps the example focused.

DNS records are keyed by the `zone_id` returned from the domain lookup. SPF and DMARC are both TXT records, while DKIM is represented by the CNAME record supplied to the service. After the records are written, `email.domain.verify` asks the mail side to recheck the same domain. The returned `verification.status` is surfaced in the result.

## Files

- `src/infrai_client.py` contains the authenticated HTTP boundary and envelope handling.
- `src/matter_service.py` contains domain onboarding, typed matter input, and the three delivery decisions.
- `scripts/run_example.py` is the application-shaped entry point.
- `tests/test_matter_service.py` checks the signed-document decision and request boundary without network access.

## License

MIT

## Setting up for real use: Legaltech Domain Email Python

Quick start is above. For a real deployment you'll also need: The details below apply to Legaltech Domain Email Python.

**Account & key**

**Legaltech Domain Email Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Legaltech Domain Email Python: Email deliverability (required for real sending)**
- **Legaltech Domain Email Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Legaltech Domain Email Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Legaltech Domain Email Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.

## Further reading

- [Go Email Suppression Removal With Auditable Signup Delivery State Transitions](docs/go-email-suppression-removal-with-auditable-signu-1qr1m0.md)
