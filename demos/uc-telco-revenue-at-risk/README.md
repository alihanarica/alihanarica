# Revenue at risk: a governed agent on Unity Catalog

> **This project now lives in its own repository: [alihanarica/uc-telco-revenue-at-risk](https://github.com/alihanarica/uc-telco-revenue-at-risk).** This copy stays here so that links already shared keep working; new changes go to the new repository.

**Which network faults put the most enterprise revenue at risk right now, and what should operations do first?**

A field prototype for telecom operators. It joins network incidents, SLA contracts and customer accounts in Unity Catalog, ranks open incidents by revenue at risk, and lets an agent propose the next action for each one. The agent reads only through governed SQL functions, and a person approves every proposal.

> Synthetic data. This is not a Databricks product and is not connected to any operator's systems.

![Local run of the same SQL and agent code on DuckDB: 30 open incidents ranked by revenue at risk, each with a proposed next action waiting for human approval](docs/local-run.png)

*Real output of the local harness (`python -m telco_rar.local`), synthetic data. On Databricks the same functions run in Unity Catalog with masks, row filters and grants.*

## The problem

Network operations rank incidents by technical severity. Account teams often learn about an outage when a large customer calls. The money is in other systems: the SLA penalties that will fall due, and the contracts up for renewal at accounts that keep getting hit. A partial outage at a site that carries ten Platinum contracts can cost more than a full outage at a quiet site.

I have used this pattern before. At a telecom operator, combining network faults, SLA penalties and revenue at risk in one analysis led leadership to set up a permanent business service desk and move investment to the sites at highest risk. This prototype shows how the same idea runs as a governed agent on a lakehouse.

## What it does

- Builds two gold tables from five raw tables: exposure per affected customer and per incident.
- Ranks open incidents by **revenue at risk = SLA penalty exposure + churn exposure**.
- Registers two read-only Unity Catalog functions as the agent's only tools.
- Runs an agent that proposes one of three actions per incident and says why, in plain words.
- Writes every proposal to a decision log with the data version it read. A person approves or rejects it.

## How Unity Catalog is used

| Feature | Where | Why it matters here |
|---|---|---|
| One schema per layer | `telco_raw`, `telco_gold`, `telco_agent`, `telco_gov`, `telco_audit` | Permissions follow the layers. The agent's principal only needs `telco_agent`. |
| Table and column comments | Every raw and gold table | The catalog explains the data to people and to models. |
| Column mask | `telco_raw.customers.contact_phone`, via `telco_gov.mask_contact` | Contact data is visible only to data stewards. The agent never needs it. |
| Row filter with a mapping table | Both gold tables, via `telco_gov.region_filter` and `region_access` | Regional teams see only their own region, in every query and every tool call. |
| Tags | `pii`, `domain`, `layer` | Personal data can be found across the catalog through `information_schema.column_tags`. |
| SQL table functions as tools | `telco_agent.top_incidents_at_risk`, `telco_agent.customers_at_risk` | Tools have an owner, grants and a comment a model can read. `EXECUTE` is the only right the agent needs. |
| Lineage and Delta history | Gold tables | Every decision record carries the version of the data behind it. |

```mermaid
flowchart LR
  subgraph RAW["telco_raw"]
    A["network_incidents"]
    B["customers (contact data masked)"]
    C["sla_contracts"]
    D["sites and customer_sites"]
  end
  subgraph GOLD["telco_gold (row filter by region)"]
    F["customer_exposure"]
    G["incident_exposure"]
  end
  subgraph TOOLS["telco_agent (EXECUTE only)"]
    H["top_incidents_at_risk"]
    I["customers_at_risk"]
  end
  A --> F
  B --> F
  C --> F
  D --> F
  F --> G
  G --> H
  F --> I
  H --> J["Agent proposes and explains"]
  I --> J
  J --> K[("telco_audit.agent_decisions: pending_approval")]
  K --> L["A person approves or rejects"]
```

## How revenue at risk is calculated

- **Expected outage hours** = hours open + the engineering estimate to restore.
- **SLA penalty exposure** = expected outage hours × penalty weight × penalty per hour, capped at the contract's monthly cap. Penalty weight: P1 1.0, P2 0.5, P3 0 (degraded service carries no penalty).
- **Churn exposure** = churn propensity × severity weight × 15% × annual revenue. Churn propensity rises when the contract ends within 6 or 12 months and with each complaint in the last 90 days, up to 60%.

These weights are assumptions for a first customer conversation. In a pilot they are replaced by the operator's own contract terms and churn model. A customer hit by two incidents counts in both; a pilot should remove that double count at customer level.

## Sample output

On the synthetic data there are 30 open incidents with EUR 5.5 million of revenue at risk, of which EUR 2.3 million is SLA penalty exposure. The top 10 incidents hold 67% of it.

| Rank | Incident | City | Severity | Customers | Platinum | SLA penalty exposure | Churn exposure | Revenue at risk |
|---:|---|---|---|---:|---:|---:|---:|---:|
| 1 | INC-4012 | Leipzig | P1 | 19 | 6 | EUR 339,594 | EUR 327,026 | EUR 666,620 |
| 2 | INC-4002 | Dresden | P1 | 11 | 4 | EUR 224,151 | EUR 275,369 | EUR 499,519 |
| 3 | INC-4018 | Dresden | P1 | 11 | 4 | EUR 202,417 | EUR 275,369 | EUR 477,786 |
| 4 | INC-4008 | Frankfurt | P1 | 12 | 4 | EUR 197,958 | EUR 239,215 | EUR 437,173 |
| 5 | INC-4015 | Berlin | P1 | 11 | 4 | EUR 179,221 | EUR 206,574 | EUR 385,794 |

One decision record, as the agent writes it:

```text
subject_id       INC-4012
proposed_action  dispatch_field_team_and_brief_account_managers
reason           19 enterprise customers affected at Leipzig (P1, MPLS VPN). EUR 666,620 at risk:
                 EUR 339,594 SLA penalty exposure and EUR 327,026 churn exposure. Largest exposure:
                 Nord Logistik AG (Platinum), account manager K. Richter.
tool             workspace.telco_agent.top_incidents_at_risk + customers_at_risk
data_version     <Delta version of telco_gold.incident_exposure>
status           pending_approval
```

## Run it on Databricks

1. Use Databricks Free Edition or any workspace with Unity Catalog and serverless compute.
2. In the workspace, choose **Create > Git folder** and add `https://github.com/alihanarica/alihanarica`.
3. Open `demos/uc-telco-revenue-at-risk/notebooks` and run notebooks 01 to 04 in order on serverless compute. Each notebook has a `catalog` widget; the default is `workspace`.
4. Open `telco_gold.incident_exposure` in Catalog Explorer to see the lineage, tags, row filter and history.

| Notebook | What it does |
|---|---|
| `01_setup_unity_catalog` | Schemas, raw tables with comments, column mask, row-filter mapping table, tags, decision log |
| `02_build_gold` | Gold tables, row filter, a demonstration of the filter, Delta history |
| `03_agent_tools` | The two tool functions, grants, sample calls, how to hand them to an LLM agent |
| `04_run_agent` | Agent run, decision records, approval |

## Run the tests locally

```bash
cd demos/uc-telco-revenue-at-risk
pip install -r requirements.txt
pytest -q                          # 12 tests
cd src && python -m telco_rar.local 10
```

The local harness runs the same SQL, transpiled to DuckDB with sqlglot, and the same agent code. It checks the ranking, the penalty caps, the tools and the agent's behaviour. Masks, row filters, tags and grants are Unity Catalog features, so they run only on Databricks.

## From prototype to pilot

The pilot plan is in [docs/PRD.md](docs/PRD.md). Success is agreed before the pilot starts:

| Measure | Target to go ahead |
|---|---|
| SLA penalties in the pilot region against a control region, same period | At least 10% lower |
| Top 10 incidents by revenue at risk with an approved action within 2 hours | 90% or more |
| Platinum accounts briefed by their account manager before they call in | 80% or more |
| Proposals the operations lead accepts without change | 70% or more |
| Actions taken without a person's approval | Zero |

## Design choices

- **Least privilege.** The agent's only right is `EXECUTE` on two functions. It cannot read raw tables or contact data.
- **Rules decide, people approve.** A fixed policy chooses the action, so every proposal can be explained. A model can be added for wording or tool choice (notebook 3) without changing any permission.
- **Every decision is traceable.** Each record names the tool, the Delta version of the data and the evidence rows.
- **Tool output is data, not instructions.** Incident IDs are checked against a pattern before they are used in the next call.

## Repository layout

```text
uc-telco-revenue-at-risk/
├── notebooks/         Databricks notebooks 01 to 04
├── src/telco_rar/
│   ├── data.py        synthetic data generator (seeded)
│   ├── sql.py         all SQL: layout, gold tables, tools, policies, decision log
│   ├── agent.py       the agent: tools in, proposals and decision records out
│   └── local.py       DuckDB harness for tests and local runs
├── tests/             pytest suite
└── docs/PRD.md        pilot requirements
```

## Notes

- All data is synthetic. Company and person names are generated; any match with a real company is a coincidence.
- Built with AI coding tools; designed, reviewed and tested by me.
