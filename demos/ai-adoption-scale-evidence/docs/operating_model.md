# Operating model

## Decision to improve

Should the KYC review-preparation workflow expand, change, wait or stop in each market? A shared evidence pack makes that decision explicit while preserving local accountability.

## Decision rights

| Role | Responsibility | Boundary |
| --- | --- | --- |
| Business owner | Own the business case, approve a bounded pilot, decide the response to evidence | Cannot waive legal/privacy constraints alone |
| Product owner | Own workflow/version scope, acceptance definition and product changes | Does not approve its own local clearance |
| Local market owner | Confirm cohort, readiness, training needs, operational capacity and support | Uses common metrics; explains local exceptions |
| Control owners | Assess legal, privacy, responsible AI and access evidence in their scope | Actual approval remains outside this demo |
| Scale operations lead | Maintain metric definitions, cadence, cross-market evidence, dependencies and escalation | Recommends; does not take over budgets or local business outcomes |
| Finance partner | Challenge effort baselines, allocation assumptions and claimed benefits | Does not equate capacity released with cash saved |

The code uses illustrative role names as owners, not invented people. In a real deployment these must resolve to accountable people in the organization's own systems.

## Weekly operating rhythm

1. Freeze the observation window, eligible cohort, product version and policy version. Validate event completeness and relevant exclusions.
2. Refresh evidence with local product and control owners. Missing or expired readiness is an escalation item.
3. Review adoption and quality alongside effort and cost. Investigate cohort mix or workload changes before comparing trends.
4. Present each recommendation with its reason, accountable owner and next action. Record the actual human decision and any documented exception outside this prototype.
5. Verify action completion in the next review. New market activation requires its own readiness evidence; the prior market's approval is not inherited.

## Lifecycle and gates

| Stage | Minimum evidence to advance | Typical response to a gap |
| --- | --- | --- |
| Define | Workflow boundaries, accountable owner, eligible cohort, baseline and acceptance rubric | Clarify before building |
| Validate | Product tests, human review design, support, access and scoped readiness | Hold activation |
| Observe | Comparable event window, data quality, acceptance and effort evidence | Fix telemetry or workflow |
| Expand | Positive bounded case, readiness of next market, funding and capacity decisions by owners | Adapt, hold or retire |
| Operate | Sustained adoption, quality, support and validated benefit over multiple windows | Revisit or decommission |

This release implements observation and expansion recommendations. It does not automate the lifecycle, allocate funding or decide transition to business-as-usual.

## Failure cases worth discussing

- More drafts with no increase in accepted work: inspect acceptance and rework before celebrating activity.
- High usage concentrated in a few users: compare meaningful users with the fixed eligible cohort.
- Positive modeled value but missing privacy readiness: hold expansion and escalate to the relevant owner.
- More review effort than manual work: revise the workflow or assess retirement after validating a repeated pattern.
- A compelling single week: require repeated evidence and investigate workload mix before projecting benefit.

## First bounded pilot

Start with one low-sensitivity workflow and a small, consented eligible cohort under the organization's approved controls. Establish a baseline using comparable tasks and record staff handling, review and rework separately. Keep draft correctness evaluation independent of the generation system. Review weekly with business, product, local operations and control owners.

Do not infer a rollout duration, saving percentage or regulatory approval from this repository. Evidence from the pilot should determine whether the next market is worth qualifying.
