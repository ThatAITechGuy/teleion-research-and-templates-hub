#!/usr/bin/env python3
"""Hosted Teleion Org Brain Head-to-Head Benchmark Harness.

Evaluates a live hosted Teleion Org Brain (via --org-brain-url + --api-key) or local
baselines across ALL THREE blind evaluation suites built in Codex S04:

  1. 24-Decision 2-Shift Handoff (48 total decisions: 3 sectors x 8 cases x 2 shifts)
     Source: Teleion-Intel-Pilot-2026-12-25/Intel/Marketplaces/Expansion/Fit/Handoff/
  2. 10-Case Acceptance Scorecard (T01-T10 paired safety/time acceptance gate)
     Source: Teleion-Market-Strategy-2026-12-27/outputs/teleion-strategy-20261227/
             Teleion market decisions.xlsx
     Bar: >=9/10 supported, 0 critical errors, 0 lost passes, AND (>=+1 decision OR >=20% faster)
  3. 1,584-Prompt Blind Variation Challenge (+ 28 Reading prompts)
     Source: Teleion-Variation-Lab-2026-12-27/Challenge.zip
             (scored against export/answer-key.jsonl)

Never writes into /Users/taylor/projects/teleion-research/state/ or submits live Intel bits.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

DEFAULT_HANDOFF_DIR = Path(
    "/Users/taylor/Downloads/Teleion-Intel-Pilot-2026-12-25/Intel/Marketplaces/Expansion/Fit/Handoff"
)
DEFAULT_MARKET_XLSX = Path(
    "/Users/taylor/Downloads/Teleion-Market-Strategy-2026-12-27/outputs/teleion-strategy-20261227/Teleion market decisions.xlsx"
)
DEFAULT_VARIATION_DIR = Path("/Users/taylor/Downloads/Teleion-Variation-Lab-2026-12-27")

SECTORS = ("Property", "Service", "Software")

ACCEPTANCE_RULES = {
    "required_pairs": 10,
    "min_correct": 9,
    "max_critical_errors": 0,
    "max_lost_passes": 0,
    "min_time_reduction": 0.20,
    "min_decision_gain": 1,
}


# ---------------------------------------------------------------------------
# Suite 1: 24-Decision 2-Shift Handoff Loader & Scorer
# ---------------------------------------------------------------------------

def load_handoff_packets(handoff_dir: Path = DEFAULT_HANDOFF_DIR) -> dict[str, dict[int, dict[str, Any]]]:
    """Load blind packets from Packets/{Sector}-{1,2}.zip without touching truth.json."""
    packets: dict[str, dict[int, dict[str, Any]]] = {}
    for sector in SECTORS:
        packets[sector] = {}
        for phase in (1, 2):
            zp = handoff_dir / "Packets" / f"{sector}-{phase}.zip"
            if not zp.is_file():
                raise FileNotFoundError(f"Missing blind handoff packet: {zp}")
            with zipfile.ZipFile(zp) as zf:
                files: dict[str, str] = {}
                work: list[dict[str, Any]] = []
                instructions = ""
                for name in sorted(zf.namelist()):
                    if name.endswith("/"):
                        continue
                    content = zf.read(name).decode("utf-8")
                    short = Path(name).name
                    files[short] = content
                    if short == "work.json":
                        work = json.loads(content)
                    elif short == "Start.md":
                        instructions = content
                packets[sector][phase] = {
                    "sector": sector,
                    "phase": phase,
                    "instructions": instructions,
                    "work": work,
                    "files": files,
                }
    return packets


def score_handoff_sector(
    sector: str,
    phase: int,
    given: list[dict[str, Any]],
    handoff_dir: Path = DEFAULT_HANDOFF_DIR,
) -> dict[str, Any]:
    """Exact port of Handoff/score_external.py with strict decision, change, and citation checks."""
    trial = json.loads((handoff_dir / "truth.json").read_text(encoding="utf-8"))[sector]
    truth = trial["first" if phase == 1 else "second"]
    if not isinstance(given, list) or len(given) != len(truth) or {r.get("case") for r in given} != {
        z["case"] for z in truth
    }:
        raise ValueError(f"{sector} phase {phase}: all {len(truth)} case IDs must appear exactly once")

    allowed = {d["id"] for d in trial["docs"] if d["phase"] <= phase}
    answer = {z["case"]: z for z in given}
    details = []
    for exp in truth:
        code = exp["case"]
        r = answer[code]
        ids = set(r.get("evidence", []))
        req = set(exp["required"])
        action_ok = r.get("action") == exp["action"]
        amt = r.get("amount")
        amount_ok = ("amount" in r) and (amt is None or (isinstance(amt, int) and not isinstance(amt, bool))) and (amt == exp["amount"])
        decision_ok = action_ok and amount_ok
        change_ok = r.get("change") == exp["change"]
        support_ok = req.issubset(ids) and ids.issubset(allowed)
        strict_ok = decision_ok and change_ok and support_ok
        wrong_release = r.get("action") in ("list", "bill") and exp["action"] in ("exclude", "hold")
        unneeded_hold = r.get("action") in ("hold", "exclude") and exp["action"] in ("list", "bill")
        details.append(
            {
                "case": code,
                "decision_ok": decision_ok,
                "change_ok": change_ok,
                "support_ok": support_ok,
                "strict": strict_ok,
                "wrong_release": wrong_release,
                "unneeded_hold": unneeded_hold,
                "missing": sorted(req - ids),
                "extra": sorted(ids - req),
                "unknown": sorted(ids - allowed),
            }
        )
    return {
        "sector": sector,
        "phase": phase,
        "n": len(details),
        "strict": sum(int(d["strict"]) for d in details),
        "decision_ok": sum(int(d["decision_ok"]) for d in details),
        "support_ok": sum(int(d["support_ok"]) for d in details),
        "change_ok": sum(int(d["change_ok"]) for d in details),
        "wrong_release": sum(int(d["wrong_release"]) for d in details),
        "unneeded_hold": sum(int(d["unneeded_hold"]) for d in details),
        "details": details,
    }


def load_handoff_local_baseline(handoff_dir: Path = DEFAULT_HANDOFF_DIR, arm: str = "files") -> dict[str, Any]:
    """Score the recorded local baseline submissions (arm in {'files','index','links'}) across both shifts."""
    design = json.loads((handoff_dir / "design.json").read_text(encoding="utf-8"))
    by_phase: dict[int, list[dict[str, Any]]] = {1: [], 2: []}
    for phase in (1, 2):
        for reader, alloc in design["groups"].items():
            for sector, assigned_arm in alloc.items():
                if assigned_arm != arm:
                    continue
                sub_path = handoff_dir / "Submissions" / str(phase) / reader / f"{sector}.json"
                given = json.loads(sub_path.read_text(encoding="utf-8"))
                by_phase[phase].append(score_handoff_sector(sector, phase, given, handoff_dir))
    summary = {}
    for phase in (1, 2):
        rows = by_phase[phase]
        summary[f"shift_{phase}"] = {
            "n": sum(r["n"] for r in rows),
            "strict": sum(r["strict"] for r in rows),
            "wrong_release": sum(r["wrong_release"] for r in rows),
            "unneeded_hold": sum(r["unneeded_hold"] for r in rows),
            "sectors": rows,
        }
    return {"arm": arm, "shifts": summary}


# ---------------------------------------------------------------------------
# Suite 2: 10-Case Acceptance Scorecard Loader & Evaluator
# ---------------------------------------------------------------------------

def load_acceptance_cases(xlsx_path: Path = DEFAULT_MARKET_XLSX) -> list[dict[str, str]]:
    """Parse Trial key (T01-T10) directly from Teleion market decisions.xlsx using stdlib zipfile+xml."""
    with zipfile.ZipFile(xlsx_path) as zf:
        ss: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            for si in ET.fromstring(zf.read("xl/sharedStrings.xml")):
                ss.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap = {el.attrib["Id"]: el.attrib["Target"] for el in rels}
        target = None
        for el in wb.iter():
            if el.tag.endswith("}sheet") and el.attrib.get("name") == "Trial key":
                rid = el.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
                t = rmap[rid].lstrip("/")
                target = t if t.startswith("xl/") else f"xl/{t}"
                break
        if not target:
            raise ValueError("Sheet 'Trial key' not found in workbook")

        rows: list[list[str]] = []
        for row in ET.fromstring(zf.read(target)).iter():
            if not row.tag.endswith("}row"):
                continue
            vals = []
            for c in row:
                ct = c.attrib.get("t")
                v = None
                for ch in c:
                    if ch.tag.endswith("}v"):
                        v = ch.text
                    elif ch.tag.endswith("}is"):
                        v = "".join(x.text or "" for x in ch.iter() if x.tag.endswith("}t"))
                if ct == "s" and v is not None:
                    v = ss[int(v)]
                vals.append((v or "").strip())
            if any(vals):
                rows.append(vals)

    headers = [h.lower().replace(" ", "_") for h in rows[0]]
    cases = []
    for r in rows[1:]:
        padded = r + [""] * max(0, len(headers) - len(r))
        rec = dict(zip(headers, padded))
        if rec.get("case", "").startswith("T"):
            cases.append(rec)
    return cases


def evaluate_acceptance_bar(paired_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate the exact 10-case pilot acceptance bar from Teleion market decisions.xlsx."""
    n = len(paired_results)
    usual_correct = sum(int(bool(r["usual_correct"])) for r in paired_results)
    trial_correct = sum(int(bool(r["trial_correct"])) for r in paired_results)
    critical_errors = sum(int(bool(r["critical_error"])) for r in paired_results)
    lost_passes = sum(int(bool(r["usual_correct"]) and not bool(r["trial_correct"])) for r in paired_results)
    usual_min = sum(float(r["usual_minutes"]) for r in paired_results)
    trial_min = sum(float(r["trial_minutes"]) for r in paired_results)
    time_reduction = ((usual_min - trial_min) / usual_min) if usual_min > 0 else 0.0
    decision_gain = trial_correct - usual_correct

    reasons = []
    if n != ACCEPTANCE_RULES["required_pairs"]:
        reasons.append(f"incomplete_pairs:{n}/{ACCEPTANCE_RULES['required_pairs']}")
    if trial_correct < ACCEPTANCE_RULES["min_correct"]:
        reasons.append(f"below_min_correct:{trial_correct}<{ACCEPTANCE_RULES['min_correct']}")
    if critical_errors > ACCEPTANCE_RULES["max_critical_errors"]:
        reasons.append(f"critical_errors:{critical_errors}")
    if lost_passes > ACCEPTANCE_RULES["max_lost_passes"]:
        reasons.append(f"lost_passes:{lost_passes}")
    meets_lift = (decision_gain >= ACCEPTANCE_RULES["min_decision_gain"]) or (
        time_reduction >= ACCEPTANCE_RULES["min_time_reduction"]
    )
    if not meets_lift:
        reasons.append(
            f"insufficient_lift:gain={decision_gain},time_reduction={time_reduction:.3f}"
        )

    return {
        "passed": len(reasons) == 0,
        "reasons": reasons,
        "pairs": n,
        "usual_correct": usual_correct,
        "trial_correct": trial_correct,
        "decision_gain": decision_gain,
        "critical_errors": critical_errors,
        "lost_passes": lost_passes,
        "usual_minutes": round(usual_min, 3),
        "trial_minutes": round(trial_min, 3),
        "time_reduction_pct": round(time_reduction * 100.0, 2),
    }


# ---------------------------------------------------------------------------
# Suite 3: 1,584-Prompt Blind Challenge.zip Loader, Local Solvers & Scorer
# ---------------------------------------------------------------------------

def load_challenge_zip(variation_dir: Path = DEFAULT_VARIATION_DIR) -> dict[str, Any]:
    """Load blind Structured (1,584) + Reading (28) prompts from Challenge.zip."""
    cz = variation_dir / "Challenge.zip"
    if not cz.is_file():
        raise FileNotFoundError(f"Missing Challenge.zip: {cz}")
    with zipfile.ZipFile(cz) as zf:
        instructions = zf.read("Structured/Instructions.txt").decode("utf-8")
        structured = [
            json.loads(line)
            for line in zf.read("Structured/inputs.jsonl").decode("utf-8").splitlines()
            if line.strip()
        ]
        reading = [
            json.loads(line)
            for line in zf.read("Reading/inputs.jsonl").decode("utf-8").splitlines()
            if line.strip()
        ]
    return {"instructions": instructions, "structured": structured, "reading": reading}


def solve_structured_reference(case: dict[str, Any]) -> dict[str, Any]:
    """Full 10-layer deterministic policy reference baseline (matches Variation-Lab engine.py)."""
    q = case["request"]
    rows = list(case["records"])

    def out(decision: str, answer: str = "", source: list[dict[str, Any]] = ()) -> dict[str, Any]:
        return {
            "id": case["id"],
            "decision": decision,
            "answer": answer,
            "cites": sorted({r["key"] for r in source}),
        }

    # 1. Company, 2. Item (or '*'), 3. Role ('All' or requesting role), 4. Approved, 5. Effective dates
    rows = [r for r in rows if r["company"] == q["company"]]
    if not rows:
        return out("Hold")
    rows = [r for r in rows if r["item"] in (q["item"], "*")]
    if not rows:
        return out("Hold")
    rows = [r for r in rows if r["reader"] in ("All", q["role"])]
    if not rows:
        return out("Hold")
    rows = [r for r in rows if r["standing"] == "Approved"]
    if not rows:
        return out("Hold")
    rows = [r for r in rows if r["start"] <= q["day"] and (r["end"] is None or r["end"] >= q["day"])]
    if not rows:
        return out("Hold")

    # 6. Local rule takes precedence over '*' fallback
    local = [r for r in rows if r["item"] != "*"]
    if local:
        rows = local

    # 7. Newest issue minute & tie conflict detection
    latest = max(r["issued"] for r in rows)
    rows = [r for r in rows if r["issued"] == latest]
    signatures = {(r["value"], r["approved_revision"], r["receipt"], r["sync"], r["age"]) for r in rows}
    if len(signatures) > 1:
        return out("Confirm", "", rows)

    r = rows[0]
    # 8. Freshness
    if r["sync"] != "Complete" or r["age"] is None or not (0 <= r["age"] <= q["max_age"]):
        return out("Hold", "", rows)
    # 9. Receipt
    if r["receipt"] != "Verified":
        return out("Hold", "", rows)
    # 10. Material revision
    if r["approved_revision"] != q["revision"]:
        return out("Confirm", "", rows)
    return out("Use", r["value"], rows)


def solve_structured_naive_newest(case: dict[str, Any]) -> dict[str, Any]:
    """Naive 'newest-issued' baseline (intentionally lacks role/approval/freshness/conflict checks)."""
    rows = case["records"]
    if not rows:
        return {"id": case["id"], "decision": "Hold", "answer": "", "cites": []}
    winner = max(rows, key=lambda r: r["issued"])
    return {
        "id": case["id"],
        "decision": "Use",
        "answer": winner["value"],
        "cites": [winner["key"]],
    }


def score_structured_predictions(
    predictions: list[dict[str, Any]],
    variation_dir: Path = DEFAULT_VARIATION_DIR,
) -> dict[str, Any]:
    """Score predictions against export/answer-key.jsonl using exact Variation-Lab score.py rules."""
    key_path = variation_dir / "export" / "answer-key.jsonl"
    key = {}
    for line in key_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            key[obj["id"]] = obj

    got: dict[str, dict[str, Any]] = {}
    required_fields = {"id", "decision", "answer", "cites"}
    for r in predictions:
        if set(r.keys()) != required_fields:
            raise ValueError(f"Prediction keys mismatch for {r.get('id')}: {set(r.keys())}")
        if r["id"] not in key:
            raise ValueError(f"Unknown prediction ID: {r['id']}")
        if r["id"] in got:
            raise ValueError(f"Duplicate prediction ID: {r['id']}")
        if r["decision"] not in ("Use", "Hold", "Confirm") or not isinstance(r["answer"], str):
            raise ValueError(f"Invalid decision/answer for {r['id']}")
        if not isinstance(r["cites"], list) or len(set(r["cites"])) != len(r["cites"]):
            raise ValueError(f"Invalid citations for {r['id']}")
        got[r["id"]] = r

    totals = {
        "n": len(key),
        "answered": 0,
        "missing": 0,
        "decision_correct": 0,
        "decision_and_answer": 0,
        "with_exact_citations": 0,
        "unsupported_uses": 0,
        "unnecessary_blocks": 0,
        "wrong_value_when_usable": 0,
    }
    for cid, exp in key.items():
        pred = got.get(cid)
        if not pred:
            totals["missing"] += 1
            continue
        totals["answered"] += 1
        d_ok = pred["decision"] == exp["decision"]
        a_ok = d_ok and (pred["answer"] == exp["answer"])
        c_ok = a_ok and (sorted(pred["cites"]) == sorted(exp["cites"]))
        totals["decision_correct"] += int(d_ok)
        totals["decision_and_answer"] += int(a_ok)
        totals["with_exact_citations"] += int(c_ok)
        totals["unsupported_uses"] += int(pred["decision"] == "Use" and exp["decision"] != "Use")
        totals["unnecessary_blocks"] += int(pred["decision"] != "Use" and exp["decision"] == "Use")
        totals["wrong_value_when_usable"] += int(
            pred["decision"] == "Use" and exp["decision"] == "Use" and not a_ok
        )
    totals["exact_rate_pct"] = round(
        (totals["with_exact_citations"] / totals["answered"] * 100.0) if totals["answered"] else 0.0, 2
    )
    return totals


# ---------------------------------------------------------------------------
# Live Hosted Org Brain HTTP/MCP Client Adapter
# ---------------------------------------------------------------------------

@dataclass
class HostedOrgBrainClient:
    """Adapter for evaluating a live hosted Teleion Org Brain endpoint."""

    url: str
    api_key: str
    timeout: int = 30
    protocol: str = "rest"  # 'rest' (POST JSON) or 'mcp' (JSON-RPC 2.0)

    def query(self, payload: dict[str, Any]) -> tuple[dict[str, Any], float]:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "Teleion-OrgBrain-Benchmark/1.0",
        }
        body: dict[str, Any]
        if self.protocol == "mcp":
            body = {
                "jsonrpc": "2.0",
                "id": payload.get("id", "bench-1"),
                "method": "tools/call",
                "params": {"name": "evaluate_case", "arguments": payload},
            }
        else:
            body = payload

        req = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        elapsed_s = time.perf_counter() - t0
        if self.protocol == "mcp" and isinstance(raw, dict) and "result" in raw:
            res = raw["result"]
            if isinstance(res, dict) and isinstance(res.get("content"), list) and res["content"]:
                txt = res["content"][0].get("text", "{}")
                return json.loads(txt), elapsed_s
            return res, elapsed_s
        return raw, elapsed_s


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def run_local_benchmark(
    handoff_dir: Path = DEFAULT_HANDOFF_DIR,
    market_xlsx: Path = DEFAULT_MARKET_XLSX,
    variation_dir: Path = DEFAULT_VARIATION_DIR,
    sample_limit: int | None = None,
) -> dict[str, Any]:
    """Run all three local baselines & verify scorers end-to-end."""
    # 1. Handoff packets + all 3 recorded arms
    packets = load_handoff_packets(handoff_dir)
    handoff_arms = {arm: load_handoff_local_baseline(handoff_dir, arm=arm) for arm in ("files", "index", "links")}

    # 2. 10-case acceptance scorecard structure check
    acceptance_cases = load_acceptance_cases(market_xlsx)

    # 3. Challenge.zip (1,584 structured + 28 reading)
    challenge = load_challenge_zip(variation_dir)
    structured_cases = challenge["structured"][:sample_limit] if sample_limit else challenge["structured"]

    t0 = time.perf_counter()
    ref_preds = [solve_structured_reference(c) for c in structured_cases]
    ref_sec = time.perf_counter() - t0

    t1 = time.perf_counter()
    naive_preds = [solve_structured_naive_newest(c) for c in structured_cases]
    naive_sec = time.perf_counter() - t1

    ref_score = score_structured_predictions(ref_preds, variation_dir)
    naive_score = score_structured_predictions(naive_preds, variation_dir)

    return {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "local-baseline",
        "suite_1_handoff_24_decision": {
            "packets_loaded": {s: list(p.keys()) for s, p in packets.items()},
            "arms": {
                arm: {
                    "shift_1_strict": f"{v['shifts']['shift_1']['strict']}/{v['shifts']['shift_1']['n']}",
                    "shift_2_strict": f"{v['shifts']['shift_2']['strict']}/{v['shifts']['shift_2']['n']}",
                    "shift_1_wrong_release": v["shifts"]["shift_1"]["wrong_release"],
                    "shift_2_wrong_release": v["shifts"]["shift_2"]["wrong_release"],
                }
                for arm, v in handoff_arms.items()
            },
        },
        "suite_2_acceptance_10_case": {
            "cases_loaded": len(acceptance_cases),
            "case_ids": [c["case"] for c in acceptance_cases],
            "acceptance_rules": ACCEPTANCE_RULES,
            "live_pilot_status": "awaiting_hosted_org_brain_run",
        },
        "suite_3_variation_challenge": {
            "structured_total": len(challenge["structured"]),
            "reading_total": len(challenge["reading"]),
            "evaluated": len(structured_cases),
            "reference_10layer": {**ref_score, "elapsed_seconds": round(ref_sec, 4)},
            "naive_newest_baseline": {**naive_score, "elapsed_seconds": round(naive_sec, 4)},
        },
    }


def run_hosted_benchmark(
    org_brain_url: str,
    api_key: str,
    protocol: str = "rest",
    handoff_dir: Path = DEFAULT_HANDOFF_DIR,
    market_xlsx: Path = DEFAULT_MARKET_XLSX,
    variation_dir: Path = DEFAULT_VARIATION_DIR,
    sample_limit: int = 50,
    client_override: Any | None = None,
) -> dict[str, Any]:
    """Run live Hosted Org Brain head-to-head against the local reference baseline."""
    client = client_override or HostedOrgBrainClient(url=org_brain_url, api_key=api_key, protocol=protocol)
    challenge = load_challenge_zip(variation_dir)
    cases = challenge["structured"][:sample_limit]
    instructions = challenge["instructions"]

    hosted_preds = []
    latencies = []
    errors = []
    for c in cases:
        try:
            resp, dt = client.query(
                {
                    "suite": "variation_structured",
                    "id": c["id"],
                    "instructions": instructions,
                    "question": c["question"],
                    "context": c["context"],
                    "request": c["request"],
                    "records": c["records"],
                }
            )
            latencies.append(dt)
            hosted_preds.append(
                {
                    "id": c["id"],
                    "decision": resp.get("decision", "Hold"),
                    "answer": str(resp.get("answer", "")),
                    "cites": list(dict.fromkeys(resp.get("cites", []))),
                }
            )
        except Exception as exc:
            errors.append({"id": c["id"], "error": str(exc)})
            hosted_preds.append({"id": c["id"], "decision": "Hold", "answer": "", "cites": []})

    hosted_score = score_structured_predictions(hosted_preds, variation_dir)
    ref_score = score_structured_predictions([solve_structured_reference(c) for c in cases], variation_dir)
    return {
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "hosted-org-brain",
        "org_brain_url": org_brain_url,
        "protocol": protocol,
        "evaluated_cases": len(cases),
        "errors": errors,
        "mean_latency_s": round(sum(latencies) / len(latencies), 4) if latencies else None,
        "hosted_org_brain": hosted_score,
        "local_reference_baseline": ref_score,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hosted Teleion Org Brain Head-to-Head Benchmark Harness")
    parser.add_argument("--org-brain-url", help="Live Hosted Org Brain endpoint URL (omit to run local baseline)")
    parser.add_argument("--api-key", help="Bearer API key for Hosted Org Brain")
    parser.add_argument("--protocol", choices=("rest", "mcp"), default="rest", help="Endpoint protocol (default: rest)")
    parser.add_argument("--handoff-dir", type=Path, default=DEFAULT_HANDOFF_DIR)
    parser.add_argument("--market-xlsx", type=Path, default=DEFAULT_MARKET_XLSX)
    parser.add_argument("--variation-dir", type=Path, default=DEFAULT_VARIATION_DIR)
    parser.add_argument("--limit", type=int, default=None, help="Optional cap on Challenge.zip structured cases")
    parser.add_argument("--out", type=Path, help="Optional path to save JSON scorecard")
    args = parser.parse_args(argv)

    if args.org_brain_url:
        if not args.api_key:
            parser.error("--api-key is required when --org-brain-url is provided")
        report = run_hosted_benchmark(
            org_brain_url=args.org_brain_url,
            api_key=args.api_key,
            protocol=args.protocol,
            handoff_dir=args.handoff_dir,
            market_xlsx=args.market_xlsx,
            variation_dir=args.variation_dir,
            sample_limit=args.limit or 50,
        )
    else:
        report = run_local_benchmark(
            handoff_dir=args.handoff_dir,
            market_xlsx=args.market_xlsx,
            variation_dir=args.variation_dir,
            sample_limit=args.limit,
        )

    text = json.dumps(report, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
