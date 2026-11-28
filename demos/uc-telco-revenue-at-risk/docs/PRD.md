# Pilot requirements: revenue-at-risk agent

## 1. Objective

Cut SLA penalties and avoidable churn by ranking open network incidents by the money at stake, and by briefing account teams before customers call. The pilot runs in one operations region for eight weeks, against a control region.

## 2. Users and the decisions they make

| User | Decision | What they need from the agent |
|---|---|---|
| Network operations lead (region) | Which incident gets the next field team | A ranked list with the reason for each rank |
| Account manager | Which customers to call, and what to say | The affected accounts, their SLA tier and the expected outage |
| Head of enterprise service | Whether the approach pays off | Penalties and churn against the control region |

## 3. Scope of the MVP

**In scope:** open incidents in one region; SLA terms for Platinum and Gold contracts; three proposed actions (dispatch and brief, brief only, monitor); a decision log with approval.

**Out of scope for the pilot:** automatic dispatch; automatic customer messages; credit notes; a model-based churn score (the pilot uses a simple rule and compares it with the operator's own model if one exists).

## 4. Data

| Source | Table | Owner | Refresh |
|---|---|---|---|
| Network operations | `network_incidents` | NOC | Every 5 minutes |
| Inventory | `sites`, `customer_sites` | Network planning | Daily |
| CRM | `customers` | Enterprise sales | Daily |
| Contract management | `sla_contracts` | Legal and commercial | Weekly |

Personal contact data stays in the raw layer behind a column mask. The agent does not need it.

## 5. Functional requirements

1. FR1: Rank open incidents by revenue at risk, refreshed with each incident update.
2. FR2: For each of the top N incidents, propose one action and give the reason in one or two sentences.
3. FR3: List the affected accounts for an incident, largest exposure first, with the account manager.
4. FR4: Write every proposal to the decision log with the tool, data version and evidence.
5. FR5: Let the operations lead approve or reject a proposal; record who and when.
6. FR6: Show each regional team only its own region.

## 6. Non-functional requirements

- **Security:** the agent runs as a service principal with `EXECUTE` on the tool functions only.
- **Traceability:** any decision can be traced to the data version it used.
- **Latency:** a ranked list within one minute of an incident update.
- **Explainability:** a reason a non-engineer can read, built from the tool output.

## 7. Success criteria (agreed before the pilot starts)

| Measure | Target to go ahead |
|---|---|
| SLA penalties in the pilot region against the control region, same period | At least 10% lower |
| Top 10 incidents with an approved action within 2 hours | 90% or more |
| Platinum accounts briefed before they call in | 80% or more |
| Proposals accepted without change | 70% or more |
| Actions taken without a person's approval | Zero |

## 8. Plan

| Weeks | Work | Output |
|---|---|---|
| 1 to 2 | Connect the four sources, agree the penalty and churn rules with commercial | Gold tables on real data, signed-off rules |
| 3 to 4 | Run the agent in shadow mode: it proposes, people decide as usual | Agreement rate between the agent and the operations lead |
| 5 to 8 | Live in the pilot region with approval | The measures above, weekly |

## 9. Risks

| Risk | Mitigation |
|---|---|
| Restore estimates are poor | Use the median from history by service type when the estimate is missing |
| Contract data is incomplete | Flag accounts without SLA terms instead of treating them as zero |
| Teams ignore the list | Put the list in the existing operations tool, not in a new screen |
| Double counting across incidents | De-duplicate at customer level in the pilot |

## 10. Open questions

- Which churn model does the operator already have, and can it replace the rule?
- Who signs off the penalty weights: commercial, legal or both?
