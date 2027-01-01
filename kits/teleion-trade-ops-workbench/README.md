# Teleion Blue-Collar Trade Ops Workbench (MIT)

Six zero-login, offline-first field operations tools built for HVAC, Plumbing, Electrical, Roofing, and Landscaping shops — derived directly from live `intel.teleionlabs.com/todo.json` SMB workflows and designed for instant browser use or deployment on `teams.teleionlabs.com` / `share.teleionlabs.com`.

## Included Tools
1. **Markup vs. Margin & 28-Billable-Hour Labor Floor Auditor** — exposes hidden profit leaks caused by 50% markup vs 50% gross margin and 40-hour vs 28-billable-hour overhead recovery.
2. **90-Second Rain-Delay Route Rescheduler** — wired to free NOAA National Weather Service (`api.weather.gov`) with exact 4-decimal WGS 84 precision (~30 ft) + offline fallback and bilingual EN/ES customer SMS messages.
3. **Change-Order Scope-Creep Shield** — margin-locked, printable written add-on authorization card for on-site "while you're here" requests.
4. **Good / Better / Best Flat-Rate Repair Menu Builder** — 15 pre-loaded trade jobs across HVAC, Plumbing, Electrical, Roofing, Landscaping, Garage Door, Appliance, and Carpentry.
5. **Dead-Estimate $0 Revenue Reviver** — polite 3-touch follow-up sequence and 15% revival pipeline calculator.
6. **Bilingual EN/ES Truck-Door Laminated SOP Card Generator** — print-ready side-by-side English and Spanish safety/closeout checklists.

## Quick Start (Zero Dependencies)
```bash
python3 -B trade_ops_engine.py --self-test
python3 -B serve_trade_ops.py --self-test
python3 -B serve_trade_ops.py --port 8921
```
Open `http://127.0.0.1:8921/Teleion-Trade-Ops-Workbench.html` (or open the HTML file directly offline in any browser).
