# Weekly AI scale decision memo

Synthetic demonstration. All decisions below are recommendations for a business owner.

Workflow: KYC review preparation with mandatory human review. Product: kyc-review-preparation-demo-v1.
Observation window: 2026-11-22T00:00:00Z to 2026-11-29T00:00:00Z (exclusive).

| Market | Recommendation | Meaningful adoption | Accepted attempts | Modeled net capacity value USD |
| --- | --- | --- | --- | --- |
| TR | SCALE | 80% | 29/30 | 534.45 |
| UK | ADAPT | 50% | 22/30 | 94.45 |
| SA | HOLD | 90% | 29/30 | 534.45 |
| DE | RETIRE | 80% | 26/30 | -385.55 |

## TR SCALE

Reason: Readiness, sample, adoption, acceptance and modeled-value criteria met.
Accountable role: TR KYC operations owner (illustrative role). Review by 2026-12-06.
Owner to review the evidence and propose a limited next-market validation. Obtain separate local readiness approval before activation.

## UK ADAPT

Reason: adoption below threshold 0.6; acceptance below threshold 0.85.
Accountable role: UK KYC operations owner (illustrative role). Review by 2026-12-06.
Owner to inspect rejected outputs and adoption barriers, revise workflow or enablement, and rerun a comparable observation window.

## SA HOLD

Reason: privacy: approval pending or not approved.
Accountable role: SA KYC operations owner (illustrative role). Review by 2026-12-06.
Owner to resolve readiness or evidence gaps before any expansion. Do not treat a favorable usage metric as approval.

## DE RETIRE

Reason: Negative modeled value persists across the declared window history.
Accountable role: DE KYC operations owner (illustrative role). Review by 2026-12-06.
Owner to validate the declared negative-value history, assess strategic exceptions and alternatives, and decide whether to decommission the workflow.

## Interpretation

Modeled capacity value is released staff time valued at an assumed loaded hourly cost. It is not booked savings. Acceptance is a recorded human decision, not an independently verified quality score. A minimum sample is a policy gate, not statistical confidence.

Dataset SHA-256: `fe5dfb4cbeaf6664095a9e113efbef052dfaad1788350c333eeceeda0b30066f`
Policy SHA-256: `afe11984299d6b1471c7a90d42ed73c33608f2753ff989b835efd20567832a54`

- Synthetic demonstration; no employer or patient data
- Recommendations require accountable human decisions
- Capacity value is modeled; no cash savings or causal impact established
- Readiness records are declarations, not verified legal clearances
- Window history is declared, not independently reconstructed
- SHA-256 detects changed inputs; it is not a signature or approval
