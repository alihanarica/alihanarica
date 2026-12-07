# Retail Value Office

**An operating desk for AI investment, retail decisions and benefit reviews.**

Product owner and developer: **Alihan ARICA**.

Retail leaders need to decide which AI initiatives receive scarce delivery capacity, which controls must be completed, and whether the live work earns further investment. Retail Value Office brings those decisions into one working product. A size-and-stock transfer workflow makes the operating economics visible alongside the portfolio.

[Open Retail Value Office](https://htmlpreview.github.io/?https://github.com/alihanarica/alihanarica/blob/main/retail-value-office.html) · [Download the source package](retail-value-office-source.zip)

## Open the product

Download **`retail-value-office.html`** and open it. For the editable source, tests and decision contract, download and extract **`retail-value-office-source.zip`**; its entry point is `retail-value-office/index.html`. The complete application is contained in that file. It runs without a server, account, API key or package installation.

The opening workspace contains explicitly labelled example retail initiatives and inventory. Use **JSON yükle** to bring a workspace in the same schema. Every output is recalculated from the inputs.

![Retail Value Office — AI portfolio and business decisions](retail-value-office.jpg)

## Four workspaces

| Workspace | Decision | Output |
| --- | --- | --- |
| Decision agenda | Which ready initiatives fit the investment budget and delivery capacity? | Exact subset allocation against a declared first-year cash objective; excluded initiatives and their reasons |
| AI portfolio | Who owns the business change, and can it move to the next stage? | Editable business case, baseline, success measure, build/buy/reuse choice, control checklist and stage decision record |
| Size & stock | Which matching product/size can move between stores at a positive expected contribution? | Protected donor stock, bounded quantities, recipient demand gaps, freight, donor opportunity cost and named planner decisions |
| Benefit ledger | What was measured, against which target, and how should Finance interpret it? | Period-level benefit calculation, attribution, operating costs, variance and separate cash/capacity classifications |

### A five-minute operating review

1. Open **Karar gündemi**. The starting TRY 650,000 budget and 60 delivery days fund one ready initiative. The return-resolution initiative waits for privacy review.
2. Increase the budget to TRY 800,000 and capacity to 70 days. Click **Yatırım önerisini hesapla**. Size availability and sourcing exceptions can now be funded together.
3. Open the return-resolution initiative. Record the business owner's privacy review and update the case. Its status and investment eligibility recalculate.
4. Open **Beden & stok**. One aged stock record is excluded. Increase transport cost and click **Transfer önerilerini hesapla**; uneconomic transfers leave the worklist.
5. Name the planner and record a transfer decision. Change a policy assumption: the earlier decision no longer applies to the changed proposal.
6. Open **Fayda defteri**. The invoice-review workflow has a measured capacity value below its period target. Capacity remains separate from realised cash.
7. Export the workspace JSON, the portfolio CSV or a printable decision note.

## Management decisions, implemented

### Investment allocation

The allocator checks every subset of eligible initiatives, up to 20 per review, and selects the largest combined first-year net cash value that fits **both** budget and delivery days. The objective is explicit. Capability, mandatory-control or quality investments can be assessed through their own business case and stage review.

Financial model:

```text
annual cash benefit = direct contribution assumption × adoption
capacity value = released hours × loaded hourly cost × adoption
cash from capacity = capacity value × agreed cash-capture fraction
annual net cash = cash benefit + cash from capacity − annual run cost
first-year net cash = annual net cash − implementation cost
```

The case uses a constant twelve-month operating period and an upfront implementation cost. Adoption is an explicit scenario input. Full annual run cost is retained even at low adoption. The user controls the amount of capacity that translates into cash. Planned values and measured period results are reported separately.

### Stage decisions

**Discovery → Design → POC → Live.** A transition advances one stage at a time. Business owner, baseline and success definition are needed for Design. Data, privacy/legal, security, Finance and build/buy/reuse decisions are needed for POC. Business acceptance, support handover and acceptance of the POC result are needed for Live. A named decision owner records the transition.

The browser workspace records supplied control states and decision-owner names. Organisational authentication, authoritative approvals and role enforcement belong to the deployment layer.

### Retail transfer economics

```text
available units = stock − reserved
donor surplus = max(0, available − expected demand − protection stock)
recipient gap = max(0, expected demand − available)
expected net contribution = quantity × recipient margin × sale probability
                          − quantity × donor margin × donor opportunity probability
                          − fixed freight − quantity × unit freight
```

Only the same SKU and size can move. Candidates are processed by descending expected contribution per unit; quantities use shared donor and recipient balances. The algorithm is a reproducible greedy allocation policy. A fixed freight charge applies to each proposed SKU/size movement. Demand, sale probability, donor opportunity probability and the review date are supplied inputs. Stale or future-dated observations are excluded. A recorded planner decision is tied to the exact proposal and policy basis.

### Benefit interpretation

Period value is `(baseline per unit − current per unit) × volume × unit value × attribution − period cost`. Cash, contribution margin and labour capacity have separate classifications. Finance-reviewed cash totals include only cash/contribution entries with a named Finance reviewer. A workflow can be live while awaiting its first measurement.

## Run the checks

```sh
node --test tests/engine.test.js
python3 build.py --check
```

The checks cover cash/capacity separation, committed costs at low adoption, stage restrictions, control blocks, budget and capacity allocation, inventory conservation, protection stock, dated observations, freight, invalid imports and spreadsheet formula protection. `build.py --check` verifies that the distributable HTML matches its source.

## Deployment and data

- The product uses a deterministic decision engine. AI tools and models can supply upstream observations through the declared JSON interface; this release makes no model calls.
- Inputs and decision records remain in the open browser session. JSON/CSV export and printing happen on request. Refreshing starts the opening workspace again; download a workspace to retain your changes.
- The application sends no work data to external services and loads no third-party scripts or fonts. A hosting provider receives ordinary page-request metadata.
- A first business engagement can use an approved, scoped stock or workflow extract, with a process owner agreeing the baseline, decision policy and success criteria. The desk produces the investment and operating decision record for that review.

## Ownership

Product strategy, operating design and development: **Alihan ARICA**. Built with AI coding tools, reviewed through explicit decision contracts and automated checks. MIT licensed.

[Alihan ARICA's portfolio](https://github.com/alihanarica)
