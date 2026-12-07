### Hi, I'm Alihan 👋

**Senior enterprise AI consultant and transformation leader.** I help leadership teams turn AI from pilots into governed, measurable decision systems with a business case that holds up, and I build working prototypes of the ideas I advise on.

- 💼 **Commercial leadership:** business-line budget, revenue, gross profit, pricing and partnerships; proposals, RFPs and tenders with partners and systems integrators across EMEA and APAC
- 🧭 **C-level advisory:** AI strategy, operating models and board-level business cases; presented to the Board at stc
- 📡 **Telecom AI & AIOps:** operational intelligence, network and customer-experience analytics
- 🏦 **Financial services data:** KYC, data quality and compliance-ready data platforms
- 🌍 Worked across Türkiye, Germany, the USA and Saudi Arabia · based in Istanbul
- ✍️ Writing a book on the architecture, economics and governance of autonomous enterprise decision systems

📫 [LinkedIn](https://www.linkedin.com/in/alihanarica)

---

### What I build

One idea runs through every project here: **AI proposes, deterministic rules and people decide, and every result can be checked afterwards.** The agents leave the final call to a person, the risk gates cannot be overridden by a model, and the proofs are rebuilt from scratch by an independent checker.

Small, honest, working systems rather than slideware. Every project below runs and shows a real screenshot; most have tests or a verifier that run on GitHub Actions on every change, and each README says plainly what the project does not claim. I build with AI coding assistants; the design, review and testing are mine.

#### Retail AI portfolio and operating decisions

**[Retail Value Office](RETAIL_VALUE_OFFICE.md)** — AI investment allocation, business stage gates, size-and-stock transfer decisions and a Finance review ledger. Product owner and developer: **Alihan ARICA**.

[Open the product](https://htmlpreview.github.io/?https://github.com/alihanarica/alihanarica/blob/main/retail-value-office.html) · [Product brief and source](RETAIL_VALUE_OFFICE.md) · [Automated checks](https://github.com/alihanarica/alihanarica/actions/runs/47802111444)

#### AI agents for enterprise decisions

*Field prototypes, all on synthetic data. Each one answers one business question and leaves the final decision to a person.*

<table>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/ai-receivables-agent"><img src="demos/ai-receivables-agent/screenshot-worklist.png" alt="Receivables agent worklist"></a><br>
<b><a href="https://github.com/alihanarica/ai-receivables-agent">Receivables agent</a></b><br>
<i>Which invoices should collections chase today, and why?</i> Ranks every open invoice, explains each priority, drafts the next action for a person to approve and puts a number on the value.<br>
<a href="https://htmlpreview.github.io/?https://github.com/alihanarica/ai-receivables-agent/blob/main/index.html"><b>Live demo</b></a> · JavaScript, one HTML file
</td>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/agent-payment-trust"><img src="demos/agent-payment-trust/screenshot-queue.png" alt="Agent payment trust decision queue"></a><br>
<b><a href="https://github.com/alihanarica/agent-payment-trust">Agent payment trust</a></b><br>
<i>Should a card issuer approve, step up or decline a purchase made by an AI agent?</i> Weighs agent identity, the cardholder's mandate, behaviour and threat intelligence, with reasons, a decision record and a break-even value case.<br>
<a href="https://htmlpreview.github.io/?https://github.com/alihanarica/agent-payment-trust/blob/main/index.html"><b>Live demo</b></a> · JavaScript, Node tests
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/ai-adoption-scale-evidence"><img src="https://raw.githubusercontent.com/alihanarica/ai-adoption-scale-evidence/main/docs/scorecard.svg" alt="AI adoption scale evidence scorecard: rating and justification per market cohort"></a><br>
<b><a href="https://github.com/alihanarica/ai-adoption-scale-evidence">AI adoption scale evidence</a></b><br>
<i>Is this AI workflow ready to scale, or should it adapt, hold or retire?</i> Rates four market cohorts on seven policy checks (usage, human acceptance, review, value and readiness) and explains each recommendation in one paragraph.<br>
<a href="https://htmlpreview.github.io/?https://github.com/alihanarica/ai-adoption-scale-evidence/blob/main/examples/index.html"><b>Interactive demo</b></a> · Python, CI-verified output
</td>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/uc-telco-revenue-at-risk"><img src="demos/uc-telco-revenue-at-risk/docs/local-run.png" alt="Revenue at risk agent output"></a><br>
<b><a href="https://github.com/alihanarica/uc-telco-revenue-at-risk">Revenue at risk on Unity Catalog</a></b><br>
<i>Which network faults put the most enterprise revenue at risk, and what should operations do first?</i> Ranks open incidents by SLA penalties plus churn exposure; the agent reads only through governed SQL functions.<br>
Databricks Unity Catalog, SQL, DuckDB test harness
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/uc-kyc-review-agent"><img src="demos/uc-kyc-review-agent/docs/local-run.png" alt="KYC review agent output"></a><br>
<b><a href="https://github.com/alihanarica/uc-kyc-review-agent">KYC review agent on Unity Catalog</a></b><br>
<i>Which KYC reviews can be cleared today, and which need a person?</i> Five checks per review, clear, review or escalate, no personal data reaching the agent and four-eyes approval.<br>
Databricks Unity Catalog, column masks, row filters
</td>
<td width="50%" valign="top">
<a href="demos/plant-production-at-risk"><img src="demos/plant-production-at-risk/screenshot-card.png" alt="Plant production at risk: maintenance priorities"></a><br>
<b><a href="demos/plant-production-at-risk">Plant production at risk</a></b><br>
<i>Which equipment alerts put the most production, energy and safety at risk, and what should maintenance do first?</i> Prices each alert as expected loss over 30 days, applies spares, safety class and the maintenance window, and explains every action for a planner to approve.<br>
<a href="https://htmlpreview.github.io/?https://github.com/alihanarica/alihanarica/blob/main/demos/plant-production-at-risk/index.html"><b>Live demo</b></a> · JavaScript, Node tests
</td>
</tr>
</table>

#### Verification and risk engineering

<table>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/ramsey-blueprint"><img src="https://raw.githubusercontent.com/alihanarica/ramsey-blueprint/main/docs/images/r33-explained.svg" alt="R(3,3) = 6 explained"></a><br>
<b><a href="https://github.com/alihanarica/ramsey-blueprint">Ramsey Blueprint</a></b><br>
<i>Can you trust a proof that only a computer can check?</i> Three known Ramsey bounds, re-checked by machine: Lean 4 checks the proofs and the formally verified CakeML checker re-checks the certificates. One command rebuilds everything in a sandbox.<br>
Lean 4, CakeML <code>cake_lpr</code>, Linux Landlock · <a href="https://github.com/alihanarica/ramsey-blueprint/releases">v1.0.1</a>
</td>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/morpheus"><img src="https://raw.githubusercontent.com/alihanarica/morpheus/main/docs/images/demo-run.png" alt="Morpheus demo run"></a><br>
<b><a href="https://github.com/alihanarica/morpheus">Morpheus</a></b><br>
<i>Can an automated trading system say no by default?</i> A paper-first research engine for newly listed on-chain tokens. A failed check or missing data means no trade, a deterministic risk gate that no AI component can override has the final say, and real money needs two separate manual unlocks.<br>
Python, Pydantic v2, SQLite WAL · paper mode by default
</td>
</tr>
</table>

#### Simulation and geospatial analysis

<table>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/flow-lab-cfd"><img src="https://raw.githubusercontent.com/alihanarica/flow-lab-cfd/main/docs/screenshots/tb3-airflow.jpg" alt="Flow Lab CFD airflow around an aircraft"></a><br>
<b><a href="https://github.com/alihanarica/flow-lab-cfd">Flow Lab CFD</a></b><br>
<i>How does air flow around this shape?</i> Load a 3D model and see speed, pressure and streamlines in the browser, computed by OpenFOAM, the open-source CFD solver used in industry and research.<br>
OpenFOAM, Three.js, Python, Docker
</td>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/aegis-geo-mvp"><img src="https://raw.githubusercontent.com/alihanarica/aegis-geo-mvp/main/docs/screenshots/beirut-dashboard.png" alt="AegisGeo Beirut 2020 satellite analysis"></a><br>
<b><a href="https://github.com/alihanarica/aegis-geo-mvp">AegisGeo</a></b><br>
<i>After a disaster at a port, how much damage is there, and what does the policy pay?</i> Compares free Sentinel-1 radar and Sentinel-2 optical images from before and after, counts ships, estimates a parametric payout and seals the evidence.<br>
Python, FastAPI, STAC, Sentinel-1/2
</td>
</tr>
</table>

#### Applied tools

*Local apps I use myself. The screenshots are from real runs.*

<table>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/trading-scorer"><img src="https://raw.githubusercontent.com/alihanarica/trading-scorer/main/docs/screenshots/strategy-scores.png" alt="Trading Score Board strategy results"></a><br>
<b><a href="https://github.com/alihanarica/trading-scorer">Trading Score Board</a></b><br>
<i>How does a stock look across 15 trading strategies, honestly labelled?</i> Scores Borsa Istanbul and global stocks, separates direction, execution and volatility signals, and states each method's limits. No orders, no broker.<br>
Python, Streamlit, scikit-learn, yfinance
</td>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/jobradar"><img src="https://raw.githubusercontent.com/alihanarica/jobradar/main/docs/screenshots/dashboard.png" alt="JobRadar dashboard"></a><br>
<b><a href="https://github.com/alihanarica/jobradar">JobRadar</a></b><br>
<i>Which senior roles are worth my time this week?</i> Scans public job boards on demand, filters by region and relevance, and scores postings against my profile with a local LLM. No cloud API, no automatic applications.<br>
Python, SQLite, Ollama
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="https://github.com/alihanarica/sinav-hazirlik"><img src="https://raw.githubusercontent.com/alihanarica/sinav-hazirlik/main/docs/screenshots/transkript.png" alt="Sınav Hazırlık transcript screen"></a><br>
<b><a href="https://github.com/alihanarica/sinav-hazirlik">Sınav Hazırlık</a></b><br>
<i>An exam-prep app for Anadolu University distance-learning students.</i> Upload a course's materials once; it parses past exams, explains every option, plans study days up to the exam and calculates the transcript average. Turkish interface, runs locally.<br>
Python, FastAPI, React
</td>
<td width="50%" valign="top"></td>
</tr>
</table>

Private work in maritime situational awareness, passive airspace sensing and network-security tooling is available on request.

**Toolbox:** Python · SQL · Databricks Unity Catalog and Delta Lake · DuckDB · FastAPI · Streamlit · React · scikit-learn · Lean 4 · OpenFOAM · geospatial (STAC, Sentinel) · local LLMs (Ollama) · GitHub Actions · data governance & AI risk frameworks
