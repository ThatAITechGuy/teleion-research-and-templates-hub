#!/usr/bin/env python3
"""
Teleion Blue-Collar Trade Ops Engine (MIT, Pure Python Stdlib).

Turns the highest-ROI SMB trade workflows from intel.teleionlabs.com/todo.json
into deterministic, offline-capable calculators, checklists, and Org Brain exports:
  1. Markup vs. Margin & 28-Billable-Hour Labor Floor Auditor
  2. 90-Second Rain-Delay Route Rescheduler (4-decimal WGS84 NWS compatible)
  3. Change-Order Scope-Creep Shield (margin-locked on-site add-on card)
  4. Good / Better / Best Flat-Rate Repair Menu Builder (15 trade presets)
  5. Dead-Estimate $0 Revenue Reviver (3-touch respectful follow-up kit)
  6. Bilingual EN/ES Truck-Door Laminated SOP Card Generator

Usage:
  python3 -B trade_ops_engine.py --self-test
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
from typing import Any


def audit_markup_vs_margin(
    parts_cost: float,
    labor_hours: float,
    tech_wage_per_hr: float,
    burden_pct: float,
    weekly_overhead: float,
    billable_hours_per_week: float = 28.0,
    quoted_price: float = 0.0,
    target_margin_pct: float = 50.0,
) -> dict[str, Any]:
    """Audit real gross margin vs naive markup under a true 28-billable-hour shop floor."""
    if billable_hours_per_week <= 0:
        raise ValueError("billable_hours_per_week must be > 0")
    if not (0.0 < target_margin_pct < 95.0):
        raise ValueError("target_margin_pct must be between 0 and 95")

    loaded_wage = tech_wage_per_hr * (1.0 + burden_pct / 100.0)
    overhead_per_billable_hr = weekly_overhead / billable_hours_per_week
    true_break_even_hr = loaded_wage + overhead_per_billable_hr
    direct_job_cost = parts_cost + (labor_hours * true_break_even_hr)
    recommended_price = direct_job_cost / (1.0 - target_margin_pct / 100.0)
    naive_markup_price = direct_job_cost * (1.0 + target_margin_pct / 100.0)

    actual_price = quoted_price if quoted_price > 0 else naive_markup_price
    actual_profit = actual_price - direct_job_cost
    actual_margin_pct = (actual_profit / actual_price) * 100.0 if actual_price > 0 else 0.0
    leak_per_job = max(0.0, recommended_price - actual_price)

    return {
        "loaded_wage_per_hr": round(loaded_wage, 2),
        "overhead_per_billable_hr": round(overhead_per_billable_hr, 2),
        "true_break_even_hr": round(true_break_even_hr, 2),
        "direct_job_cost": round(direct_job_cost, 2),
        "naive_markup_price": round(naive_markup_price, 2),
        "recommended_margin_price": round(recommended_price, 2),
        "evaluated_quote_price": round(actual_price, 2),
        "actual_gross_profit": round(actual_profit, 2),
        "actual_gross_margin_pct": round(actual_margin_pct, 2),
        "margin_leak_per_job": round(leak_per_job, 2),
        "annual_leak_at_250_jobs": round(leak_per_job * 250.0, 2),
    }


def format_nws_point_url(lat: float, lon: float) -> str:
    """Enforce NOAA api.weather.gov 4-decimal WGS84 coordinate cap (~30 ft / 10 m)."""
    return f"https://api.weather.gov/points/{round(lat, 4):.4f},{round(lon, 4):.4f}"


def build_rain_delay_plan(
    route_stops: list[dict[str, Any]],
    rain_day: str,
    makeup_day: str,
    company_name: str,
) -> dict[str, Any]:
    """Generate 90-second rain-day shift messages (EN + ES) preserving stop order."""
    messages = []
    for idx, stop in enumerate(route_stops, 1):
        name = str(stop.get("customer", f"Customer #{idx}")).strip()
        window = str(stop.get("window", "Morning")).strip()
        lang = str(stop.get("lang", "en")).lower()
        if lang == "es":
            sms = (
                f"Hola {name}, somos {company_name}. Por lluvia fuerte el {rain_day}, "
                f"movimos su visita ({window}) al {makeup_day} en el mismo horario para cuidar su propiedad. "
                f"Responda OK para confirmar o CAMBIO si prefiere otra hora."
            )
        else:
            sms = (
                f"Hi {name}, this is {company_name}. Due to rain forecast on {rain_day}, "
                f"we shifted your {window} service slot to {makeup_day} (same window) so we don't rut your yard or rush the job. "
                f"Reply OK to confirm or TIME for another slot."
            )
        messages.append({"stop": idx, "customer": name, "lang": lang, "new_day": makeup_day, "window": window, "sms": sms})
    return {
        "company": company_name,
        "rain_day": rain_day,
        "makeup_day": makeup_day,
        "stops_rescheduled": len(messages),
        "messages": messages,
    }


def build_change_order(
    job_id: str,
    customer: str,
    addon_description: str,
    parts_cost: float,
    extra_hours: float,
    break_even_hr: float,
    target_margin_pct: float = 50.0,
) -> dict[str, Any]:
    """Create a margin-locked on-site written add-on authorization before extra work starts."""
    cost = parts_cost + extra_hours * break_even_hr
    price = round(cost / (1.0 - target_margin_pct / 100.0), 2)
    return {
        "change_order_id": f"CO-{job_id}",
        "customer": customer,
        "addon_description": addon_description,
        "estimated_cost": round(cost, 2),
        "locked_margin_pct": round(target_margin_pct, 1),
        "approved_addon_price": price,
        "authorization_text": (
            f"CHANGE ORDER CO-{job_id}: Customer {customer} authorizes additional work — "
            f"'{addon_description}' — for a flat add-on total of ${price:,.2f} (not included in original scope). "
            f"Work begins only upon written/text approval."
        ),
    }


STARTER_FLAT_RATE_MENU: list[dict[str, Any]] = [
    {"trade": "HVAC", "job": "Capacitor + Contactor Tune-Up", "base_cost": 118.0},
    {"trade": "HVAC", "job": "Blower Motor Replacement", "base_cost": 365.0},
    {"trade": "HVAC", "job": "Condensate Drain Clear + Float Switch", "base_cost": 110.0},
    {"trade": "Plumbing", "job": "50-Gal Gas Water Heater Swap", "base_cost": 940.0},
    {"trade": "Plumbing", "job": "Main Sewer Line Camera + Augering", "base_cost": 195.0},
    {"trade": "Plumbing", "job": "Pressure Reducing Valve (PRV) Replacement", "base_cost": 225.0},
    {"trade": "Electrical", "job": "200A Panel Surge + Breaker Audit", "base_cost": 280.0},
    {"trade": "Electrical", "job": "Level-2 EV Charger Circuit Install", "base_cost": 490.0},
    {"trade": "Roofing", "job": "Pipe Boot & Flashing Leak Seal Pack", "base_cost": 165.0},
    {"trade": "Roofing", "job": "Ridge Vent + Shingle Storm Patch", "base_cost": 310.0},
    {"trade": "Lawn/Landscape", "job": "Spring Aeration + Overseed (1/4 Acre)", "base_cost": 145.0},
    {"trade": "Lawn/Landscape", "job": "Drainage French Drain Run (30 ft)", "base_cost": 520.0},
    {"trade": "Garage Door", "job": "Dual Torsion Spring + Roller Rebuild", "base_cost": 210.0},
    {"trade": "Appliance", "job": "Commercial Cooler Evaporator Fan + Seal", "base_cost": 240.0},
    {"trade": "Handyman/Carpentry", "job": "Exterior Pre-Hung Door + Weatherstrip", "base_cost": 390.0},
]


def build_good_better_best(job_name: str, base_cost: float, target_margin_pct: float = 52.0) -> dict[str, Any]:
    good = round(base_cost / (1.0 - target_margin_pct / 100.0), 2)
    better = round(good * 1.28, 2)
    best = round(good * 1.68, 2)
    return {
        "job": job_name,
        "tiers": [
            {"tier": "Good", "price": good, "warranty": "1-Year Parts & Labor", "scope": "Direct code-compliant fix to restore safe operation today."},
            {"tier": "Better", "price": better, "warranty": "3-Year Parts & Labor", "scope": "Fix + wear-item upgrade + full safety & pressure/amp test."},
            {"tier": "Best", "price": best, "warranty": "5-Year Priority Warranty", "scope": "Premium commercial-grade assembly + annual maintenance check + priority dispatch."},
        ],
    }


def build_dead_estimate_reviver(customer: str, job_name: str, original_quote: float, company_name: str) -> list[dict[str, str]]:
    return [
        {
            "touch": "Day 1 (Low-Friction Check-In)",
            "text": f"Hi {customer}, quick check-in from {company_name} on the ${original_quote:,.0f} quote we sent for {job_name}. Did you already get that squared away, or would you like us to hold a morning slot next week?",
        },
        {
            "touch": "Day 5 (Good/Better Option)",
            "text": f"Hi {customer}, if timing or budget was the snag on {job_name}, we can also split it into a smaller starter repair option first. Happy to send a 2-line option if helpful — {company_name}.",
        },
        {
            "touch": "Day 12 (Polite File Close)",
            "text": f"Hi {customer}, I'm closing out open quotes from earlier this season so we don't bug you. If {job_name} comes back up anytime, just reply to this text and we'll pull your measurements right back up — {company_name}.",
        },
    ]


def build_bilingual_truck_sop(title_en: str, title_es: str, steps_pairs: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "card_type": "laminated_truck_door_sop",
        "title_en": title_en,
        "title_es": title_es,
        "steps": [{"step": i, "en": en, "es": es} for i, (en, es) in enumerate(steps_pairs, 1)],
    }


def export_org_brain_bundle(company_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "teleion.trade_ops_org_brain_export.v1",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "company_name": company_name,
        "org_brain_destination": "https://brain.teleionlabs.com/",
        "mcp_endpoint": "https://app.teleionlabs.com/mcp/v1",
        "payload": payload,
    }


def self_test() -> int:
    # 1. Verify classic 50% markup vs 50% margin leak trap!
    res = audit_markup_vs_margin(
        parts_cost=200.0,
        labor_hours=4.0,
        tech_wage_per_hr=32.0,
        burden_pct=25.0,
        weekly_overhead=2800.0,
        billable_hours_per_week=28.0,
        quoted_price=0.0,
        target_margin_pct=50.0,
    )
    assert math.isclose(res["loaded_wage_per_hr"], 40.0, abs_tol=0.01)
    assert math.isclose(res["overhead_per_billable_hr"], 100.0, abs_tol=0.01)
    assert math.isclose(res["true_break_even_hr"], 140.0, abs_tol=0.01)
    assert math.isclose(res["direct_job_cost"], 760.0, abs_tol=0.01)
    assert math.isclose(res["naive_markup_price"], 1140.0, abs_tol=0.01)
    assert math.isclose(res["recommended_margin_price"], 1520.0, abs_tol=0.01)
    assert math.isclose(res["margin_leak_per_job"], 380.0, abs_tol=0.01)

    # 2. NWS 4-decimal rounding
    u = format_nws_point_url(40.335648, -75.926874)
    assert u == "https://api.weather.gov/points/40.3356,-75.9269", f"unexpected {u}"

    # 3. Rain delay EN+ES
    rd = build_rain_delay_plan(
        [{"customer": "Oak St Clinic", "window": "8-10 AM", "lang": "en"}, {"customer": "Familia Rivera", "window": "10-12 PM", "lang": "es"}],
        "Thursday",
        "Friday",
        "Maple Street Heating & Air",
    )
    assert rd["stops_rescheduled"] == 2 and "lluvia" in rd["messages"][1]["sms"]

    # 4. Change order shield
    co = build_change_order("402", "Miller Residence", "Install condensate float safety switch", 28.0, 0.5, 140.0, 50.0)
    assert math.isclose(co["approved_addon_price"], 196.0, abs_tol=0.01)

    # 5. Good/Better/Best + 15 presets
    assert len(STARTER_FLAT_RATE_MENU) == 15
    gbb = build_good_better_best("Capacitor + Contactor Tune-Up", 118.0, 52.0)
    assert len(gbb["tiers"]) == 3 and gbb["tiers"][0]["price"] < gbb["tiers"][1]["price"] < gbb["tiers"][2]["price"]

    # 6. Reviver + Bilingual SOP + Org Brain export
    rev = build_dead_estimate_reviver("Pat Jordan", "50-Gal Water Heater Swap", 2150.0, "Maple Street Plumbing")
    assert len(rev) == 3
    sop = build_bilingual_truck_sop(
        "Pre-Departure Truck Safety Check",
        "Revision de Seguridad Antes de Salir",
        [("Lock ladder straps and rear latches", "Asegurar correas de escalera y puertas traseras")],
    )
    exp = export_org_brain_bundle("Maple Street Demo", {"audit": res, "rain": rd, "co": co, "gbb": gbb, "sop": sop})
    assert exp["schema_version"] == "teleion.trade_ops_org_brain_export.v1"

    print(json.dumps({"self_test": "PASS", "checks": 6, "sample_margin_leak_per_job": res["margin_leak_per_job"], "annual_leak_250_jobs": res["annual_leak_at_250_jobs"]}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Teleion Blue-Collar Trade Ops Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    print("Run with --self-test or open Teleion-Trade-Ops-Workbench.html via serve_trade_ops.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
