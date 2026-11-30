# Production at risk: maintenance priorities for a process plant

### Which equipment alerts put the most production, energy and safety at risk in the next 30 days, and what should maintenance do first?

**[Open the live demo](https://htmlpreview.github.io/?https://github.com/alihanarica/alihanarica/blob/main/demos/plant-production-at-risk/index.html)** &nbsp;·&nbsp; [View the code](index.html)

![Maintenance priorities with the reasons and decision record for the main air blower](screenshot-card.png)

Condition monitoring in a refinery or chemical plant raises more alerts than a maintenance team can act on. Every alert looks urgent, the maintenance window is fixed, and the planner has to choose. This prototype turns equipment-health signals into a ranked list of actions, with the money and the safety reason behind each one, and a value case a plant's finance team can check.

Industrial software vendors sell asset performance and process analytics that do this at scale. This prototype is independent of all of them. It shows how I would frame the decision with a plant's managers and how I would make the value case.

## What it does

- **It prices each alert** as the expected loss over the next 30 days: the chance of failure times the lost margin and repair cost if it fails, plus the extra energy the equipment burns while it runs degraded.
- **It applies the plant's context.** An installed spare removes the production loss. Safety-critical equipment above a set failure chance goes to the unit manager, whatever the money says. The date of the next maintenance window decides whether a medium risk can wait.
- **It separates energy losses from failure risk.** A fouled heat exchanger rarely fails, but it can cost thousands of dollars a day in fuel. That is a cleaning-schedule question, and the prototype says so.
- **It recommends one of five actions** and explains each one in up to three plain sentences, with a decision record that the planner approves or changes.
- **It only reads.** It takes no control action and changes nothing in the plant.

## How it decides

| Rule | Action |
|---|---|
| Safety class A and a chance of failure of 25% or more | Escalate to the unit manager |
| Installed spare and a chance of failure of 40% or more | Switch to standby and repair |
| At least 70% of the expected loss is extra energy, failure chance below 10%, expected loss of USD 50k or more | Plan the cleaning for the next window |
| Expected loss of USD 250k or more, or USD 50k or more with a 25% chance of failure and the next window beyond 30 days | Act this week |
| Expected loss of USD 50k or more | Plan for the next window |
| Anything else | Monitor |

In the sample morning, 20 open alerts carry about USD 2.0 million of expected loss, and the top five hold about two thirds of it. Two go to the unit manager, four need action this week, two switch to a standby, six wait for the window and six are monitored. One of the two escalations is a pair of tank level transmitters that disagree: almost no money at stake, but an overfill risk, so a person decides.

In a real plant the chance of failure would come from condition models and the site's failure history. Rules like these stay as guardrails, so every priority has a reason that maintenance and operations can check.

## What it is worth

![Value case with editable assumptions and three scenarios](screenshot-value-case.png)

For an invented refinery with 18 unit-days of unplanned downtime a year at USD 280,000 of lost margin per unit-day:

- unplanned downtime avoided (15%): about **USD 756,000**
- energy saved (1% of a USD 90 million energy bill): about **USD 900,000**
- emergency repairs avoided (2% of USD 40 million maintenance spend): about **USD 800,000**
- less USD 1.2 million a year for software and services
- **net benefit: about USD 1.3 million a year; payback in about six months**

The low case, at half the base savings, only breaks even. Every assumption is editable on the page, so the conversation with a plant's finance team starts from their own numbers.

## Selling it to a plant

| Who | Their question | What they need to see |
|---|---|---|
| Plant manager | Will this keep the units running through the next turnaround? | Expected loss in the next 30 days, ranked, with the few actions that remove most of it |
| Maintenance and reliability leads | Will this add alarms or remove them? | Fewer, better work orders; every priority explained; the planner keeps the final say |
| Operations | Will maintenance take my unit down at the wrong moment? | Actions tied to installed spares and the maintenance window, not to the alert count |
| Finance | What does it return, and when? | A value case built on the plant's own downtime, energy and maintenance figures |
| OT security and IT | What does it connect to, and who can change what? | Read-only data access, no control actions, a decision record for every recommendation |

## How a pilot proves it

| Measure | Target to go ahead |
|---|---|
| Unplanned downtime on the pilot units, against the previous 12 months, over 6 months | At least 15% lower |
| Share of recommendations the planner accepts | 70% or more |
| Open alerts that need a person each day | At least 30% fewer |
| Fuel use per tonne on units with fouling alerts | Measured and reported monthly |
| Recommendations without reasons; control actions taken by the software | Zero |

I used this method in enterprise software sales: when customer, seller and partner agreed the acceptance and return criteria at the start, pilots ran 30% to 40% shorter.

## Run and test

- Open `index.html` in any browser. One file, no dependencies, no API key; no data leaves the page.
- Tests: run `node --test` in this folder (Node 18 or later). Nine tests cover the expected-loss formula, the safety escalation, spares, the maintenance window, energy-led cases, reasons and determinism.

## Notes

- This is an independent field prototype. It is not a product of any automation or software vendor and uses no vendor's data, interfaces or brand.
- The plant, units, equipment tags and figures are invented.

Built with AI coding tools by [Alihan Arıca](https://www.linkedin.com/in/alihanarica), November 2026.
