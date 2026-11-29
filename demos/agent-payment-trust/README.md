# Trust decisions for AI-agent payments

> **This project now lives in its own repository: [alihanarica/agent-payment-trust](https://github.com/alihanarica/agent-payment-trust).** This copy stays here so that links already shared keep working; new changes go to the new repository.

### When an AI agent pays for a cardholder, should the issuer approve, ask for a passkey or decline?

**[Open the live demo](https://htmlpreview.github.io/?https://github.com/alihanarica/alihanarica/blob/main/demos/agent-payment-trust/index.html)** &nbsp;·&nbsp; [View the code](index.html) &nbsp;·&nbsp; [Sales play and training outline](docs/sales-play.md)

![Decision queue with the reasons behind a declined agent purchase and its decision record](screenshot-queue.png)

AI agents are starting to buy things for people. For a card issuer this creates two risks at once. If every agent purchase looks unusual, good customers are declined. If agents are treated like people, fraud moves into the agent channel.

Card networks are building trust layers for this. Mastercard, for example, [announced trust and intelligence services for its Agent Pay programme](https://www.mastercard.com/global/en/news-and-trends/press/2026/september/new-trust-and-intelligence-services.html) in September 2026. This prototype is independent of any such product. It shows the decision an issuer has to make on each agent purchase, and how I would take a service like this to banks across Eastern Europe, the Middle East and Africa (EEMEA).

## What it does

- **It scores each agent purchase** on five groups of signals: who the agent is, whether the card is held as a token bound to the agent, whether the purchase fits the cardholder's mandate, how it compares with the card's history, and threat intelligence on the merchant and the card.
- **It decides:** approve, step up with a passkey, or decline. Two hard rules always decline: an expired mandate, and a breached card used by an unknown agent.
- **It explains every decision** in up to three plain sentences and writes a decision record with the rules version.
- **It gives context its due weight.** When a verified agent acts inside a valid mandate, unusual-looking behaviour counts half. A trip booked with an airline, a hotel and a taxi in one session is not flagged as velocity.
- **A person reviews every step-up and decline.** The analyst confirms or overrides, and the record shows which.

## How it decides

| Signal | Risk points |
|---|---|
| Agent registered but not verified / unknown | 12 / 35 |
| Card stored with the merchant / plain card number, instead of an agent-bound token | 8 / 18 |
| Card seen in a recent breach feed | 30 |
| No cardholder mandate with the purchase | 25 |
| Amount above the mandate limit | 25 |
| Merchant category outside the mandate | 30 |
| Amount 3 to 6 times / more than 6 times the card's usual purchase | 12 / 22, halved inside a verified mandate |
| Three or more merchants in ten minutes, outside one mandate session | 18 |
| Merchant listed as compromised / less than 30 days old / higher-risk category | 30 / 8 / 10 |

Under 25 points: approve. 25 to 54: step-up. 55 or more: decline. In the sample morning of 24 purchases, 13 are approved, 6 go to a step-up and 5 are declined.

The scoring is rule-based on purpose: every point has a reason that a risk committee can read. In a real service the weights would come from models trained on confirmed outcomes, with rules like these kept as guardrails.

## What it is worth

![Value case with editable assumptions and three scenarios](screenshot-value-case.png)

For an invented mid-size issuer with 12 million agent purchases a year at an average of USD 70:

- fraud losses avoided: about **USD 441,000**
- 180,000 good purchases no longer declined, worth about **USD 101,000** in issuer income
- less USD 72,000 for step-up checks and USD 200,000 for the service
- **net benefit: about USD 270,000 a year**

The service breaks even at about **5.1 million agent purchases a year**. In a sales conversation that is the number that matters: it tells an issuer when to start, and it makes the low case honest. At half the base effect, the service only breaks even. Every assumption is editable on the page.

## Taking it to market in EEMEA

| Buyer | What they buy | What proves it |
|---|---|---|
| Large issuers | The full decision service in their authorisation flow, with analyst review | Lower fraud and fewer false declines on agent purchases against a control group |
| Mid-size issuers | Signal and decision packages, through their processor | Approval rate on agent purchases, with no rise in fraud |
| Acquirers and payment providers | Agent identity checks at checkout and merchant risk reports | Chargeback rate on agent-initiated orders |
| Agent platforms and wallets | Registration and verification, so issuers recognise their agents | Payment success rate of verified agents |

Three packages keep the first step small: **Signal** (agent likelihood and identity on each authorisation), **Decision** (the full score with mandate checks, reasons and step-up routing) and **Assurance** (analyst queue, decision records and a monthly report for risk committees).

Routes to market: direct for large issuers; through processors for mid-size banks that already buy fraud services that way; and with agent platforms, whose registered agents make the issuer's decision easier.

## How a pilot proves it

| Measure | Target to go ahead |
|---|---|
| Fraud on agent purchases, against a control group over 90 days | At least 20% lower |
| False declines on agent purchases | At least 15% lower |
| Passkey checks completed by the cardholder | 85% or more |
| Analyst handling time per reviewed case | No higher than today |
| Declines without a stated reason; decisions without a full record | Zero |

I used this method in AI sales: when customer, seller and partner agreed the acceptance and return criteria at the start, pilots ran 30% to 40% shorter.

## Run and test

- Open `index.html` in any browser. One file, no dependencies, no API key; no data leaves the page.
- Tests: run `node --test` in this folder (Node 18 or later). Nine tests cover the decisions, the hard rules, mandate sessions, the behaviour discount, reasons and determinism.

## Notes

- This is an independent field prototype. It is not a product of any card network and uses no network's data, interfaces or brand.
- The issuer, agents, merchants, cards and figures are invented.

Built with AI coding tools by [Alihan Arıca](https://www.linkedin.com/in/alihanarica), November 2026.
