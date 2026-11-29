# Metric contract

## Observation boundary

One product version, one workflow and a common half-open time interval `[window_start, window_end)`. All timestamps must include timezone information. `as_of` must be at or after the window end. The policy limits how old the window can be. Market cohorts are explicit, nonempty and unique.

An event is one workflow attempt with a globally unique ID and a cohort user ID. All attempts carry human effort and token counts. No event or output contains a review-packet body, customer identity or employer information. Fixture identities are fabricated.

## Adoption and acceptance

Meaningful adoption counts each eligible user once, after at least one accepted output. An accepted output must be human reviewed and record positive review effort. An active user has at least one attempt; activity alone does not qualify as meaningful adoption.

Acceptance denominator includes rejected and abandoned attempts. A recorded acceptance does not prove correctness, factual accuracy or policy compliance. A real deployment would need independent quality checks and defined defect categories.

Review coverage counts all reviewed attempts, including rejected outputs. A coverage value below the configured threshold prevents SCALE. The required review is a workflow rule, not evidence that a reviewer exercised sound judgment.

The tool does not measure overall workflow attainment: it lacks a count of all eligible business tasks, including tasks completed without AI. That denominator must be supplied in a production design before claiming penetration of the full workflow.

## Effort and economic model

For each attempt:

```text
credited baseline = manual baseline minutes if accepted, otherwise 0
net capacity minutes = credited baseline - AI handling - review - rework
```

All effort fields represent human time. AI handling is staff preparation and interaction time; it is not machine latency. Review and rework must not overlap. The baseline excludes AI-related effort and is assumed comparable in this synthetic fixture.

At market level:

```text
token cost = input tokens * assumed input price / 1,000,000
           + output tokens * assumed output price / 1,000,000
modeled capacity value = sum(net capacity minutes) / 60 * loaded hourly cost
modeled net capacity value = modeled capacity value - token cost
                          - window support allocation - window enablement allocation
cost per accepted output = (token + support + enablement) / accepted outputs
```

Cost per accepted output excludes staff handling, review and rework, which are already accounted for in net capacity. It is an allocated operating-cost measure, not fully loaded unit economics. Zero accepted outputs yield `null`, never zero cost per success.

The fixture uses USD throughout for comparability, without currency conversion. Token rates are invented assumptions, not current vendor pricing. Support and enablement allocations are synthetic. Benefits are capacity estimates, not reductions in payroll or booked profit. No annualization is performed.

## Readiness contract

Each of six controls has status, owner, evidence reference, market, product version, issue time and expiry time. The issue time must be at or before `as_of`, and expiry must be strictly after it. Invalid evidence fails closed. No score averages away a missing control.

These records describe a proposed control interface; they are not actual legal approvals. The engine trusts declared statuses and references. Evidence retrieval, approver authentication, revocation, evidence integrity and jurisdiction-specific policy are future work.

## Persistence and confidence

`negative_value_windows` is a declared count supplied in the fixture. The prototype does not reconstruct or verify that history. The retirement recommendation explicitly requires owner validation. Minimum attempt/user counts are management policy choices, not sample-size calculations or statistical confidence bounds.

SHA-256 fingerprints use canonical JSON with sorted keys and no insignificant whitespace. Matching hashes identify the same input content; they do not establish who created it or whether it is truthful.
