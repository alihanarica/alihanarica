"""Synthetic data for the revenue-at-risk demo.

Everything here is invented: sites, companies, people and figures. The generator is
deterministic for a given seed, so the notebooks, the local run and the tests all see
the same data.
"""
import random
from datetime import date, datetime, timedelta

AS_OF = datetime(2026, 11, 30, 9, 0)

CITIES = [
    ("Munich", "South"), ("Augsburg", "South"), ("Nuremberg", "South"), ("Stuttgart", "South"),
    ("Frankfurt", "West"), ("Cologne", "West"), ("Düsseldorf", "West"),
    ("Hamburg", "North"), ("Bremen", "North"), ("Hanover", "North"),
    ("Berlin", "East"), ("Leipzig", "East"), ("Dresden", "East"),
]
REGIONS = sorted({r for _, r in CITIES})

PREFIXES = ["Alpen", "Nord", "Rhein", "Isar", "Elbe", "Spree", "Main", "Hansa", "Donau", "Weser",
            "Lech", "Mosel", "Ruhr", "Neckar", "Havel"]
SECTORS = ["Logistik", "Bau", "Pharma", "Handel", "Energie", "Finanz", "Medien", "Maschinenbau",
           "Klinikum", "Software", "Versicherung", "Chemie"]
SUFFIXES = ["GmbH", "AG", "SE"]
MANAGERS = ["A. Becker", "M. Schulz", "L. Wagner", "S. Hoffmann", "J. Koch", "K. Richter",
            "T. Wolf", "N. Neumann", "P. Braun", "C. Zimmermann"]

SEGMENTS = {"Large enterprise": (60_000, 220_000), "Mid-market": (8_000, 45_000),
            "Public sector": (15_000, 90_000)}
SLA_BY_TIER = {  # availability target, penalty per outage hour, monthly cap as share of revenue
    "Platinum": (99.99, 0.020, 0.30),
    "Gold": (99.95, 0.010, 0.20),
    "Silver": (99.90, 0.000, 0.00),
}
SERVICES = ["Dedicated internet", "MPLS VPN", "SIP trunk", "Cloud connect", "5G campus network"]

# Column definitions: (name, type, comment). Types are Databricks SQL types.
SCHEMAS = {
    "sites": [
        ("site_id", "STRING", "Network site (point of presence)"),
        ("city", "STRING", "City of the site"),
        ("region", "STRING", "Operations region; used by the row filter"),
        ("technology", "STRING", "Main access technology at the site"),
    ],
    "customers": [
        ("customer_id", "STRING", "Enterprise customer ID"),
        ("company_name", "STRING", "Company name (synthetic)"),
        ("segment", "STRING", "Customer segment"),
        ("region", "STRING", "Home region of the account"),
        ("account_manager", "STRING", "Account manager (synthetic)"),
        ("contact_phone", "STRING", "Customer contact phone; personal data, masked by policy"),
        ("monthly_revenue_eur", "DOUBLE", "Monthly recurring revenue in EUR"),
        ("contract_end_date", "DATE", "End of the current contract term"),
        ("complaints_90d", "INT", "Complaints logged in the last 90 days"),
    ],
    "customer_sites": [
        ("customer_id", "STRING", "Enterprise customer ID"),
        ("site_id", "STRING", "Site that carries this customer's service"),
    ],
    "sla_contracts": [
        ("customer_id", "STRING", "Enterprise customer ID"),
        ("sla_tier", "STRING", "Platinum, Gold or Silver"),
        ("availability_target", "DOUBLE", "Contracted availability, in percent"),
        ("penalty_per_hour_eur", "DOUBLE", "Penalty per hour of outage, in EUR"),
        ("monthly_penalty_cap_eur", "DOUBLE", "Maximum penalty per month, in EUR"),
    ],
    "network_incidents": [
        ("incident_id", "STRING", "Network incident ID"),
        ("site_id", "STRING", "Affected site"),
        ("opened_at", "TIMESTAMP", "When the incident was opened"),
        ("severity", "STRING", "P1 (service down) to P3 (degraded)"),
        ("status", "STRING", "open or restored"),
        ("affected_service", "STRING", "Service affected at the site"),
        ("hours_open", "DOUBLE", "Hours since the incident was opened"),
        ("est_restore_hours", "DOUBLE", "Engineering estimate of hours left to restore"),
    ],
}


def generate(seed: int = 7) -> dict:
    """Return {table_name: list_of_row_dicts} for all raw tables."""
    rnd = random.Random(seed)

    sites = []
    for i in range(60):
        city, region = CITIES[i % len(CITIES)]
        sites.append({"site_id": f"SITE-{100 + i}", "city": city, "region": region,
                      "technology": rnd.choice(["Fibre", "Fibre", "Microwave", "5G"])})
    sites_by_region = {r: [s for s in sites if s["region"] == r] for r in REGIONS}

    customers, customer_sites, sla = [], [], []
    names = set()
    for i in range(400):
        while True:
            name = f"{rnd.choice(PREFIXES)} {rnd.choice(SECTORS)} {rnd.choice(SUFFIXES)}"
            if name not in names:
                names.add(name)
                break
        segment = rnd.choices(list(SEGMENTS), weights=[25, 55, 20])[0]
        low, high = SEGMENTS[segment]
        region = rnd.choice(REGIONS)
        revenue = round(rnd.uniform(low, high), 2)
        end = (AS_OF + timedelta(days=rnd.randint(-30, 900))).date()
        cid = f"CUST-{1000 + i}"
        customers.append({
            "customer_id": cid, "company_name": name, "segment": segment, "region": region,
            "account_manager": rnd.choice(MANAGERS),
            "contact_phone": f"+49 {rnd.randint(30, 911)} {rnd.randint(1000000, 9999999)}",
            "monthly_revenue_eur": revenue, "contract_end_date": end,
            "complaints_90d": rnd.choices([0, 1, 2, 3, 5], weights=[50, 25, 12, 8, 5])[0],
        })
        n_sites = rnd.choices([1, 2, 3], weights=[55, 30, 15])[0]
        for s in rnd.sample(sites_by_region[region], k=min(n_sites, len(sites_by_region[region]))):
            customer_sites.append({"customer_id": cid, "site_id": s["site_id"]})
        tier = {"Large enterprise": rnd.choice(["Platinum", "Platinum", "Gold"]),
                "Public sector": rnd.choice(["Platinum", "Gold", "Gold"]),
                "Mid-market": rnd.choice(["Gold", "Silver", "Silver"])}[segment]
        target, per_hour_share, cap_share = SLA_BY_TIER[tier]
        sla.append({"customer_id": cid, "sla_tier": tier, "availability_target": target,
                    "penalty_per_hour_eur": round(revenue * per_hour_share, 2),
                    "monthly_penalty_cap_eur": round(revenue * cap_share, 2)})

    incidents = []
    for i in range(45):
        site = rnd.choice(sites)
        hours_open = round(rnd.uniform(0.5, 30), 1)
        status = "open" if i < 30 else "restored"
        incidents.append({
            "incident_id": f"INC-{4000 + i}", "site_id": site["site_id"],
            "opened_at": AS_OF - timedelta(hours=hours_open),
            "severity": rnd.choices(["P1", "P2", "P3"], weights=[20, 40, 40])[0],
            "status": status, "affected_service": rnd.choice(SERVICES),
            "hours_open": hours_open,
            "est_restore_hours": round(rnd.uniform(0.5, 12), 1) if status == "open" else 0.0,
        })

    return {"sites": sites, "customers": customers, "customer_sites": customer_sites,
            "sla_contracts": sla, "network_incidents": incidents}


def as_of_date() -> date:
    return AS_OF.date()
