# AI Adoption and Scale Evidence

> Latest version and updates: [github.com/alihanarica/ai-adoption-scale-evidence](https://github.com/alihanarica/ai-adoption-scale-evidence)

**A runnable case study for deciding where an AI workflow is ready to expand.**

A KYC preparation assistant can generate more prepared reviews while creating more review work, uneven adoption or unresolved local risks. This project brings usage, human acceptance, effort, cost and readiness into one evidence pack, so an accountable owner can decide what to do next.

**Portfolio case study by Alihan Arica. Synthetic data, AI-assisted implementation.** It represents a proposed management approach, not a historical multi-country deployment, an employer project or a validated compliance system. No Pfizer affiliation, internal information or endorsement is implied.

[Open the interactive demo](https://htmlpreview.github.io/?https://github.com/alihanarica/alihanarica/blob/main/demos/ai-adoption-scale-evidence/examples/index.html) · [Read the decision memo](examples/decision_memo.md) · [Inspect the evidence JSON](examples/evidence.json) · [Decision policy](data/policy.json) · [Operating model](docs/operating_model.md)

![Portfolio evidence overview with four explained recommendations](docs/portfolio-overview.svg)

## The case in 60 seconds

One KYC review-preparation workflow is evaluated across four illustrative market cohorts. Each cohort has ten eligible users and thirty observed attempts over the same seven-day window. Each prepared review packet requires human review before acceptance. Acceptance here means that the preparation is usable by a reviewer; it does not mean a customer is cleared or a KYC case is closed. The engine produces different recommendations from comparable evidence.

| Market scenario | Recommendation | What changes the decision |
| --- | --- | --- |
| Türkiye | **SCALE** | Readiness, adoption, acceptance and modeled value meet the stated policy |
| United Kingdom | **ADAPT** | Too few eligible users reach meaningful use; acceptance also falls below the threshold |
| Saudi Arabia | **HOLD** | Privacy readiness remains pending, despite favorable usage and modeled value |
| Germany | **RETIRE** | Handling and review effort outweigh the baseline; negative value persists in the declared history |

These are constructed scenarios, not claims about those countries, their regulations or actual staff performance. Geography is an illustrative grouping variable. The engine does not infer local legal requirements.

## Run it

Python **3.10 or later**. Standard library only. No API key, model download, package installation or external network call is required.

Download this repository or clone it, then run from its root:

```bash
python3 -m scale_evidence --as-of 2026-11-29T00:00:00Z --out output
python3 -m unittest discover -s tests -v
```

Open `output/index.html` in a browser. It works offline; filters let you inspect each recommendation. The same command also writes:

| File | Purpose |
| --- | --- |
| `output/index.html` | Portfolio view, readiness evidence, owners, actions and cost breakdown |
| `output/evidence.json` | Machine-readable metrics, reasons and input/policy fingerprints |
| `output/decision_memo.md` | Concise weekly decision brief for accountable owners |

The observation date is explicit so the example is reproducible. A later date beyond the configured freshness limit is rejected rather than silently presenting old evidence as current. To inspect the checked-in version without running Python, download and open [`examples/index.html`](examples/index.html).

## What is measured

| Measure | Definition | Why it matters |
| --- | --- | --- |
| Meaningful adoption | Unique eligible users with at least one accepted, reviewed output / fixed eligible cohort | Repeated activity by a few people cannot inflate adoption |
| Acceptance | Human-accepted outputs / all attempts | Generation volume alone is insufficient |
| Review coverage | Human-reviewed attempts / all attempts | Shows whether the required review step was recorded |
| Net capacity hours | Baseline credit for accepted outputs minus AI handling, review and rework effort across all attempts | Rejected work retains its effort cost and earns no baseline credit |
| Modeled net capacity value | Net capacity hours × assumed loaded hourly labor cost minus token, support and enablement costs | Makes a proposed economic benefit and its assumptions inspectable |
| Readiness | Current, scoped, owner-attributed evidence for six controls | A favorable usage metric cannot override a missing clearance |

**Modeled capacity is not realized cash savings.** Baselines, labor rates, token prices and cost allocations are illustrative assumptions. Acceptance is a human-recorded decision, not independently measured correctness. The case does not establish causal impact or statistical significance. See [the metric contract](docs/metric_contract.md).

## How recommendations are made

The configurable policy applies in this order. It is ordinary deterministic code, not an LLM judging another LLM.

1. Reject invalid or stale measurement inputs: duplicate events, unknown cohort users, incompatible product versions, future/out-of-window events or invalid effort/token values.
2. **HOLD** if legal, privacy, responsible AI, access, support or localization evidence is missing, expired, pending or scoped to another market/version.
3. **HOLD** if the observation sample is below the declared minimum.
4. **RETIRE** if current modeled value is negative and the declared negative-window history meets the persistence rule. The owner must validate that history before acting.
5. **ADAPT** if adoption, acceptance, review coverage or modeled value falls short.
6. Otherwise, **SCALE** means propose a limited next-market validation, subject to separate local readiness evidence and human authorization.

Minimum sample gates prevent decisions from empty data; they do not prove confidence. Retirement is a recommendation, not automated decommissioning. Transition to business-as-usual needs longer-term stability evidence and is outside this version.

```mermaid
flowchart TD
    A["Workflow events and eligible cohorts"] --> B["Validate scope and measurement window"]
    C["Readiness records and decision policy"] --> D["Evaluate gates and metrics"]
    B --> D
    D --> E["Evidence pack and explained recommendation"]
    E --> F["Accountable owner decides and records action"]
```

## Decisions the evidence supports

- The owner can trace every recommendation to a rule, an observation window and input/policy hashes.
- A common metric contract makes cohorts comparable without assuming identical local readiness.
- A positive business case can still be blocked by missing readiness evidence.
- The decision memo names the accountable role, next action and review date.
- A price change can reverse the recommendation while usage stays constant; the tests exercise that case.

The hashes detect changed inputs; they do not authenticate evidence or prove an approval occurred. There is no signing authority or immutable ledger in this prototype.

## Relationship to AI adoption and scaling leadership

| Management responsibility | Artifact in this repository |
| --- | --- |
| Common adoption and measurement standards | [Metric contract](docs/metric_contract.md) and [policy](data/policy.json) |
| Consistent readiness and escalation criteria | Scoped control records and fail-closed rules in the [engine](scale_evidence/engine.py) |
| Portfolio visibility and action ownership | [Dashboard](examples/index.html) and [decision memo](examples/decision_memo.md) |
| Reuse across markets | One versioned product, one measurement window, common event definitions |
| Responsible economic interpretation | Review/rework cost treatment and explicit capacity-value limitations |

The demonstration uses the workflow concept in Alihan's existing [KYC review agent](../uc-kyc-review-agent), a synthetic governed-agent prototype related to his German bank workflow experience. This companion uses independent synthetic observations; it does not ingest telemetry from that agent or claim a deployed integration. It does not demonstrate clinical decision support, pharmaceutical approvals or production-scale operation. [The operating model](docs/operating_model.md) explains decision rights, escalation and the work needed before a real pilot.

## Verification

The repository contains **18 automated tests** covering readiness precedence, approval expiry/scope, stale/future observations, empty samples, duplicate events, cohort integrity, required review, cost sensitivity, adoption deduplication, negative-value persistence, timezone equivalence, safe HTML output and reproducibility.

```bash
python3 -m unittest discover -s tests -v
python3 -m scale_evidence --as-of 2026-11-29T00:00:00Z --out output
diff examples/evidence.json output/evidence.json
```

GitHub Actions runs the same checks on pushes and pull requests. A configured workflow is not a claim that hosted CI has passed; inspect the actual run status.

## Scope and next development step

The current input is a synthetic fixture. Readiness records and prior-window counts are declared inputs. The tool does not connect to corporate systems, verify permissions, assess review-packet correctness, authenticate approvers or run a model. It deliberately refuses files not labeled synthetic.

Before using this design in a real pilot: agree the eligible cohort and baseline method; add authenticated telemetry and deduplication at ingestion; implement actual authorization and retention; verify approvals with control owners; evaluate output quality independently; and validate adoption and benefit across successive windows. Do not publish real workplace events or personal identifiers in this repository.

## Project layout

```text
scale_evidence/       deterministic engine, offline dashboard renderer and CLI
data/                synthetic events and versioned policy
examples/            generated HTML, JSON and decision memo
docs/                metric contract and operating model
tests/               behavioral and failure-case tests
.github/workflows/   reproducible verification
```

**Author and purpose:** Alihan Arica portfolio. Implemented with OpenAI Codex assistance; no sole-engineering claim is made. This public case is intended to support discussion of adoption measurement and scaling decisions alongside actual career evidence.

MIT license. See [LICENSE](LICENSE).
