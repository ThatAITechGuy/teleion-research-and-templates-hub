# Local review before the no-save check

Use this optional Python 3.10+ helper to find missing evidence or an earlier attempt. It performs no network operations, sends no content and prints only review codes. It does not read credentials, validate compliance or decide whether a fact is true.

Run from this directory with a local JSON file outside the repository.

```sh
python3 -I -B review_draft.py /path/to/private-input.json
python3 -B -m unittest -v
```

### Fictional input

```json
{
  "decision": "Does the buyer need a new attachment?",
  "counterexample": "Only the appointment time changed.",
  "bit": {
    "title": "An old attachment can outlive a revised estimate",
    "link": "https://example.org/guide?edition=A",
    "text": "The online estimate changes while the emailed copy stays the same."
  },
  "source": {
    "url": "https://example.org/guide?edition=A",
    "http": 200,
    "text": "The online estimate changes. The emailed copy stays the same.",
    "anchors": ["online estimate", "emailed copy"]
  },
  "prior": []
}
```

Keep the reviewed passage in the local capture only where permitted. Use short supporting phrases as anchors. If available, put the HTML page title in an optional `title` field inside `source` so an error title is checked even if the page has a normal menu. Do not publish the capture. The object above is a local review format, never a request body for the service.

The optional `prior` list accepts a link, a title if known and the last observed state. For an existing entry, compare its content before considering an extra search question. A waiting or uncertain submission needs reconciliation. A refusal requires an actual reason and a verified fix. The helper preserves path case and document parameters while ignoring fragments and tracking fields beginning with `utm_`. A URL match is evidence to review, not an automatic merge.

### What still needs a reviewer

- A 200 response can contain a generic error page. Check the document title, version and exact supporting passage.
- A numerical overlap can hide a unit error. One test deliberately gives a price per member and claims a price per office. The lexical check cannot tell them apart.
- A precise process rule can have no numbers. Never add a date, price or percentage just to increase a score.
- Confirm what happens after the proposed edit and under a similar condition that should preserve the old answer. Check the relevant primary source in its current scope.
- The service's no-save check and an authorized submission remain separate. Follow the [local research desk guide](../../RUNBOOK.md) for the current review path.
