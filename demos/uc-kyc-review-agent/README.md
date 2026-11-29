# KYC review agent: governed checks on Unity Catalog

> **This project now lives in its own repository: [alihanarica/uc-kyc-review-agent](https://github.com/alihanarica/uc-kyc-review-agent).** This copy stays here so that links already shared keep working; new changes go to the new repository.

**Which KYC reviews can be cleared today, and which need a person?**

A field prototype for banks. It runs the routine checks of a KYC refresh in Unity Catalog, sorts the review queue into clear, review and escalate, and lets an agent prepare each case for the reviewer. The agent never sees a name or a date of birth, never closes a case, and records every proposal with the data and rules version it used.

> Synthetic data. This is not a Databricks product and is not connected to any bank's systems.

![Local run of the same SQL and agent code on DuckDB: 240 open reviews sorted into clear, review and escalate, each proposal waiting for a reviewer](docs/local-run.png)

*Real output of the local harness (`python -m kyc_review.local`), synthetic data. On Databricks the same functions run in Unity Catalog with masks, row filters and grants.*

## The problem

KYC refresh queues grow faster than teams. Most cases are routine: a valid identity document, a name and date of birth that match, a clean screening result. Analysts still open every case to confirm this, and the few cases that need judgement wait in the same queue as the rest.

Small differences cause a lot of the manual work. A passport reads MUELLER while the customer record says Müller; a plain comparison flags it, a person clears it. On this synthetic queue, 52 of 240 reviews (22%) would fail a simple name comparison and pass once names are transliterated the way German and Turkish names are written on documents.

I worked on this problem in a 14-month AI and KYC project at a German bank, where I defined the document checking workflows. This prototype shows the same workflow as a governed agent on a lakehouse.

## What it does

- Loads the output of a document-reading step from a Unity Catalog **volume** into a table, so lineage starts at the files.
- Runs five checks per open review: identity document present and valid, name match after transliteration, date of birth match, scan quality, and screening.
- Sorts each review into **propose_clear**, **needs_review** or **escalate**, with the findings in plain words.
- Registers three read-only Unity Catalog functions as the agent's only tools. None returns personal data.
- Runs an agent that works through the queue in due-date order and writes a decision record for each case. A reviewer decides.

## How Unity Catalog is used

| Feature | Where | Why it matters here |
|---|---|---|
| Volume | `kyc_raw.kyc_documents` | Document extraction records are governed files, with the same permissions model as tables. |
| One schema per layer | `kyc_raw`, `kyc_gold`, `kyc_agent`, `kyc_gov`, `kyc_audit` | The agent's principal only needs `kyc_agent`. |
| Column masks | Names and dates of birth in `customers` and `documents`, via `kyc_gov.mask_text` and `mask_date` | Only data stewards see personal data. Everyone else, including the agent, sees masked values. |
| Data minimisation in the gold layer | `kyc_gold.review_checks` | Holds check results and scores, not names or dates of birth. |
| Row filter with a mapping table | `review_checks`, via `kyc_gov.region_filter` and `region_access` | Reviewers see only their own branch regions, in every query and every tool call. |
| Tags | `pii`, `domain`, `layer`, `contains_pii` | Personal data can be found across the catalog through `information_schema.column_tags`. |
| SQL table functions as tools | `next_reviews_due`, `review_check_details`, `queue_summary` | Tools have an owner, grants and a comment a model can read. `EXECUTE` is the only right the agent needs. |
| Lineage and Delta history | From the volume to `review_checks` | Every decision record carries the version of the data and of the rules behind it. |

```mermaid
flowchart LR
  V[("kyc_raw.kyc_documents volume: extraction records")] --> D["kyc_raw.documents (names and dates masked)"]
  C["kyc_raw.customers (names and dates masked)"] --> G
  R["kyc_raw.kyc_reviews"] --> G
  S["kyc_raw.screening_hits"] --> G
  D --> G["kyc_gold.review_checks: scores and findings only; row filter by region"]
  G --> T1["next_reviews_due"]
  G --> T2["review_check_details"]
  G --> T3["queue_summary"]
  T1 --> A["Agent prepares each case"]
  T2 --> A
  A --> L[("kyc_audit.review_decisions: pending_approval")]
  L --> P["A reviewer clears, routes or escalates"]
```

## The rules

| Check | Rule |
|---|---|
| Identity document | A passport, national ID or residence permit, not expired on the review date |
| Name | Similarity of at least 0.92 after lower case and transliteration (ä = ae, ö = oe, ü = ue, ß = ss, ı = i) |
| Date of birth | Same date on the document and in the customer record |
| Scan quality | Document-reading confidence of at least 0.90 |
| Screening | Below 0.60 counts as clear; 0.85 or more escalates |

**propose_clear** needs every check to pass. **escalate** applies to strong screening matches and high-risk customers, whatever the other checks say. Everything else is **needs_review**, with the failed checks listed. The thresholds sit in one place (`RULES` in `src/kyc_review/sql.py`) so a compliance team can own them; their hash is stored with every decision.

## Sample output

On the synthetic queue of 240 open reviews:

| Outcome | Reviews | Share |
|---|---:|---:|
| propose_clear | 151 | 63% |
| needs_review | 61 | 25% |
| escalate | 28 | 12% |

The most common findings among the rest: expired identity document (20), high-risk customer (18), unclear scan (12), possible screening match (8) and no identity document (8).

Two decision records, as the agent writes them:

```text
KYC-70020  propose_clear
  New product review, medium risk, due 2026-11-04 (26 days overdue). All checks passed: valid national id,
  name match 1.00, date of birth matches, scan confidence 0.97, no relevant screening match.
  Reviewer confirms the checks and closes the case.

KYC-70201  needs_review
  New product review, low risk, due 2026-11-04 (26 days overdue). Findings: possible screening match;
  name does not match document. Route to a KYC analyst to resolve the findings.
```

Each record also stores the tool names, the Delta version of `review_checks`, the rules version and the check results as evidence. It stores no personal data.

## Run it on Databricks

1. Use Databricks Free Edition or any workspace with Unity Catalog and serverless compute.
2. In the workspace, choose **Create > Git folder** and add `https://github.com/alihanarica/alihanarica`.
3. Open `demos/uc-kyc-review-agent/notebooks` and run notebooks 01 to 04 in order on serverless compute. Each notebook has a `catalog` widget; the default is `workspace`.
4. Open `kyc_gold.review_checks` in Catalog Explorer to see the lineage back to the volume, the tags and the row filter.

| Notebook | What it does |
|---|---|
| `01_setup_unity_catalog` | Schemas, volume, raw tables, documents loaded from the volume, column masks, row-filter mapping table, tags, decision log |
| `02_build_checks` | The checks table, row filter, outcome and findings summary, Delta history |
| `03_agent_tools` | The three tool functions, grants, sample calls, how to hand them to an LLM agent |
| `04_run_agent` | Agent run, decision records, a reviewer's approval |

## Run the tests locally

```bash
cd demos/uc-kyc-review-agent
pip install -r requirements.txt
pytest -q                          # 14 tests
cd src && python -m kyc_review.local 20
```

The local harness runs the same SQL, transpiled to DuckDB with sqlglot, and the same agent code. The tests check every rule, the transliteration, the queue order, and that no personal data reaches the gold layer, the tools or the decision log. Volumes, masks, row filters, tags and grants are Unity Catalog features, so they run only on Databricks.

## From prototype to pilot

The pilot plan is in [docs/PRD.md](docs/PRD.md). Success is agreed before the pilot starts:

| Measure | Target to go ahead |
|---|---|
| Proposed clears that a senior reviewer confirms in a back-test on closed cases | 98% or more |
| Cases the agent proposes to clear that a reviewer later reopens | Under 1% |
| Median time to close a routine review | At least 30% lower |
| Reviews that pass their due date | At least 25% fewer |
| Cases closed without a reviewer's decision | Zero |

## Design choices

- **The agent sees results, not people.** Tools return check results and scores. A guard stops the run if a tool ever returns a personal field.
- **Rules decide, people approve.** The checks are fixed SQL with thresholds a compliance team signs off. A model can help with wording or with reading documents, without changing who decides.
- **Four eyes on every clear.** The agent proposes; a reviewer closes. High-risk customers and strong screening matches always go to a compliance officer.
- **Every decision is traceable.** Each record names the tools, the Delta version of the checks and the version of the rules.

## Repository layout

```text
uc-kyc-review-agent/
├── notebooks/         Databricks notebooks 01 to 04
├── src/kyc_review/
│   ├── data.py        synthetic data generator (seeded), with planted problems
│   ├── sql.py         all SQL: layout, rules, checks, tools, policies, decision log
│   ├── agent.py       the agent: tools in, proposals and decision records out
│   └── local.py       DuckDB harness for tests and local runs
├── tests/             pytest suite
└── docs/PRD.md        pilot requirements
```

## Notes

- All data is synthetic, including the screening lists. Names are generated; any match with a real person is a coincidence.
- This is a prototype of a workflow, not a compliance product. A bank's own AML and KYC policies decide the rules.
- Built with AI coding tools; designed, reviewed and tested by me.
