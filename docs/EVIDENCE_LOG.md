# Platform evidence log

Use this template when a platform restricts an account, applies an automation
label, or someone makes a false statement about VOIDAI, VOIDASI GPT, the bot, or
the operator.

Keep the completed log outside the public repository. Store original files in a
private `legal-evidence/` directory, which is ignored by Git.

## Rules

- Record times in UTC.
- Save the original screenshot, export, email, or platform notice. Do not edit
  the original. Make a working copy if you need to annotate it.
- Record the exact URL, account handle, post or media id, and the platform's
  notice or appeal id.
- Compute a SHA-256 hash for each saved file:
  `sha256sum legal-evidence/case-001/notice.png`.
- Keep a chain-of-custody note: who saved the file, when, from which device,
  and where the original is stored.
- Do not store passwords, session tokens, gate keys, provider keys, or private
  messages that are not relevant to the case.
- Do not publish personal data from the log.
- Keep platform appeal confirmations and final decisions.

## Case record

| Field | Entry |
|---|---|
| Case id | `VOIDAI-YYYY-MM-DD-001` |
| Date and time (UTC) | |
| Platform or service | |
| Product affected | VOIDAI / VOIDAI BOT / VOIDASI GPT / Astra / desktop / CLI |
| Account, page, or media | |
| What happened | Restriction / suspension / automation label / impersonation / false statement / other |
| Exact wording | |
| URL or permalink | |
| Screenshot or archive file | |
| SHA-256 of the file | |
| Platform notice id | |
| Appeal id | |
| Appeal submitted (UTC) | |
| Platform response (UTC) | |
| Decision | |
| Financial loss or reach loss | |
| Next step and deadline | |
| Lawyer or adviser | |
| Notes | |

## Evidence checklist

- [ ] Full-page screenshot with the URL bar and system clock visible.
- [ ] Mobile screenshot if the issue appears only in the app.
- [ ] Platform notice or email, including headers where available.
- [ ] Appeal confirmation and reference number.
- [ ] Account export or download-your-data archive.
- [ ] A copy of the terms, community standard, or automation policy applied.
- [ ] A timestamped archive link or hash of the public post.
- [ ] A short factual timeline with no speculation.

## Escalation

1. Use the platform's own appeal route first and keep the reference.
2. Ask for human review if an automated label or enforcement is wrong.
3. Preserve the evidence before deleting or editing anything.
4. If the issue is serious or repeated, take the log to a UK media/platform
   solicitor. See [UK_PLATFORM_ENFORCEMENT.md](UK_PLATFORM_ENFORCEMENT.md).
5. Do not send a legal threat or a public accusation without advice.

This template is not legal advice.
