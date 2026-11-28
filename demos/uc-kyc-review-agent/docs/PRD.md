# Pilot requirements: KYC review agent

## 1. Objective

Close routine KYC refresh reviews faster and give analysts more time for the cases that need judgement. The pilot runs on one branch region's refresh queue for eight weeks, after a back-test on closed cases.

## 2. Users and the decisions they make

| User | Decision | What they need from the agent |
|---|---|---|
| KYC reviewer | Close a routine case | The checks behind a proposed clear, in one view |
| KYC analyst | Resolve a finding | The specific failed checks, not a generic flag |
| Compliance officer | Handle an escalation | Strong screening matches and high-risk customers first |
| Head of KYC operations | Whether the approach is safe and pays off | Back-test accuracy, reopen rate, time to close |

## 3. Scope of the MVP

**In scope:** periodic and event-driven refresh reviews for retail and business-owner customers; identity document, name, date of birth, scan quality and screening checks; three outcomes; a decision log with approval.

**Out of scope for the pilot:** onboarding of new customers; source-of-funds and source-of-wealth checks; any automatic closing of cases; contact with customers.

## 4. Data

| Source | Table or volume | Owner | Refresh |
|---|---|---|---|
| Document-reading service | `kyc_documents` volume, `documents` table | KYC operations | On arrival |
| Core banking customer master | `customers` | Customer data office | Daily |
| Case management | `kyc_reviews` | KYC operations | Hourly |
| Screening service | `screening_hits` | Compliance | On each screening run |

Names and dates of birth stay in the raw layer behind column masks. The checks table holds results only.

## 5. Functional requirements

1. FR1: Run the five checks for every open review when its data changes.
2. FR2: Sort each review into propose_clear, needs_review or escalate, and list the failed checks.
3. FR3: Work through the queue in due-date order and prepare a decision record per case.
4. FR4: Let a reviewer confirm or reject a proposal; record who and when.
5. FR5: Show each reviewer only the branch regions they cover.
6. FR6: Store the data version and the rules version with every decision.

## 6. Non-functional requirements

- **Privacy:** the agent's principal has `EXECUTE` on the tool functions only; no tool returns personal data.
- **Control:** no case closes without a reviewer's decision; high-risk customers and strong screening matches always reach a compliance officer.
- **Traceability:** any decision can be traced to the data and rules it used.
- **Change control:** rule thresholds change only through a signed-off update, which changes the rules version.

## 7. Success criteria (agreed before the pilot starts)

| Measure | Target to go ahead |
|---|---|
| Proposed clears confirmed by a senior reviewer in a back-test on closed cases | 98% or more |
| Proposed clears later reopened | Under 1% |
| Median time to close a routine review | At least 30% lower |
| Reviews that pass their due date | At least 25% fewer |
| Cases closed without a reviewer's decision | Zero |

## 8. Plan

| Weeks | Work | Output |
|---|---|---|
| 1 to 2 | Connect the four sources; compliance signs off the thresholds | Checks table on real data, rules version 1 |
| 3 to 4 | Back-test on the last six months of closed cases | Agreement rate with past decisions, by finding |
| 5 to 8 | Live on one region's queue, every proposal confirmed by a reviewer | The measures above, weekly |

## 9. Risks

| Risk | Mitigation |
|---|---|
| Document-reading errors | Low-confidence scans always go to a person; track confidence by document type |
| Name rules too strict or too loose | Tune the threshold in the back-test; review every mismatch class |
| Reviewers trust the proposal too quickly | Sample 5% of confirmed clears for a second review |
| Screening list changes | Re-run the checks for affected customers when a list is updated |

## 10. Open questions

- Which document-reading service does the bank use today, and what confidence score does it return?
- Does the bank's policy allow one reviewer to close a routine refresh, or does it require two?
