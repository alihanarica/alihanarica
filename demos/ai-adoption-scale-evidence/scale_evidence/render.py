"""Self-contained evidence views; all source strings are escaped before HTML output."""

from html import escape


def percent(value):
    return "No observations" if value is None else f"{value:.0%}"


def memo(result):
    lines = ["# Weekly AI scale decision memo", "",
             "Synthetic demonstration. All decisions below are recommendations for a business owner.", "",
             f"Workflow: {result['workflow']}. Product: {result['product_version']}.",
             f"Observation window: {result['window_start']} to {result['window_end']} (exclusive).", "",
             "| Market | Recommendation | Meaningful adoption | Accepted attempts | Modeled net capacity value USD |",
             "| --- | --- | --- | --- | --- |"]
    for m in result["markets"]:
        v = m["metrics"]
        lines.append(f"| {m['market']} | {m['recommendation']} | {percent(v['adoption'])} | "
                     f"{v['accepted']}/{v['attempts']} | {v['modeled_net_capacity_value_usd']:.2f} |")
    for m in result["markets"]:
        lines += ["", f"## {m['market']} {m['recommendation']}", "",
                  "Reason: " + "; ".join(m["reasons"]) + ".",
                  f"Accountable role: {m['business_owner']}. Review by {m['due_date']}.",
                  m["next_action"]]
    lines += ["", "## Interpretation", "",
              "Modeled capacity value is released staff time valued at an assumed loaded hourly cost. "
              "It is not booked savings. Acceptance is a recorded human decision, not an independently "
              "verified quality score. A minimum sample is a policy gate, not statistical confidence.", "",
              f"Dataset SHA-256: `{result['dataset_sha256']}`",
              f"Policy SHA-256: `{result['policy_sha256']}`", "",
              *["- " + x for x in result["limitations"]], ""]
    return "\n".join(lines)


def dashboard(result):
    e = lambda value: escape(str(value), quote=True)
    cards, rows = [], []
    for m in result["markets"]:
        v, action = m["metrics"], m["recommendation"]
        rows.append(f"<tr><th scope='row'><a href='#{e(m['market'])}'>{e(m['market'])}</a></th>"
                    f"<td><span class='badge {action.lower()}'>{action}</span></td>"
                    f"<td>{percent(v['adoption'])}<small>{v['meaningful_users']} of {v['eligible_users']} eligible</small></td>"
                    f"<td>{percent(v['acceptance'])}<small>{v['accepted']} of {v['attempts']} attempts</small></td>"
                    f"<td>{percent(v['review_coverage'])}</td>"
                    f"<td>${v['modeled_net_capacity_value_usd']:,.2f}<small>modeled, this window</small></td></tr>")
        gates = "".join(f"<li><span>{e(g['control']).replace('_', ' ')}</span>"
                        f"<strong class='{'ok' if g['pass'] else 'no'}'>{'Ready' if g['pass'] else 'Blocked'}</strong>"
                        f"<small>{e(g['reason'] or g['evidence_ref'])}</small></li>" for g in m["readiness"])
        reason = "".join(f"<li>{e(r)}</li>" for r in m["reasons"])
        cards.append(f"""<article id='{e(m['market'])}' data-action='{action}'>
<div class='cardhead'><h3>{e(m['market'])}</h3><span class='badge {action.lower()}'>{action}</span></div>
<ul class='reasons'>{reason}</ul><p>{e(m['next_action'])}</p>
<p class='owner'>{e(m['business_owner'])}<br>Decision review due {e(m['due_date'])}</p>
<details><summary>Readiness evidence and cost calculation</summary><ul class='gates'>{gates}</ul>
<dl><dt>Net staff capacity</dt><dd>{v['net_capacity_hours']:.2f} h</dd>
<dt>Modeled capacity value</dt><dd>${v['modeled_capacity_value_usd']:,.2f}</dd>
<dt>Token cost</dt><dd>${v['token_cost_usd']:.4f}</dd>
<dt>Support allocation</dt><dd>${v['window_support_cost_usd']:.2f}</dd>
<dt>Enablement allocation</dt><dd>${v['window_enablement_cost_usd']:.2f}</dd>
<dt>Input / output tokens</dt><dd>{v['input_tokens']:,} / {v['output_tokens']:,}</dd>
<dt>Prior negative windows declared</dt><dd>{m['negative_value_windows_declared']}</dd></dl></details></article>""")
    notes = "".join(f"<li>{e(x)}</li>" for x in result["limitations"])
    return f"""<!doctype html><html lang='en'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<meta http-equiv='Content-Security-Policy' content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>AI Adoption and Scale Evidence</title><style>
:root{{--ink:#172c43;--muted:#52667a;--line:#dce4eb;--bg:#f3f6f8}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1200px;margin:auto;padding:40px 32px}}header{{background:#142b43;color:white;padding:38px;border-radius:10px}}
.eyebrow{{letter-spacing:.14em;text-transform:uppercase;font-size:11px;font-weight:700;color:#bbccdb}}
h1{{font-size:36px;line-height:1.2;letter-spacing:-.03em;margin:12px 0}}header p{{max-width:850px;color:#dce6ef;margin-bottom:0}}
.notice{{padding:12px 16px;background:#fff2d2;border-left:4px solid #b67a11;margin:24px 0;font-size:14px}}
h2{{font-size:23px;margin:30px 0 12px}}h3{{font-size:21px;margin:0}}a{{color:inherit}}.meta{{color:var(--muted);font-size:13px}}
.tablewrap{{overflow-x:auto;background:white;border:1px solid var(--line);border-radius:8px}}
table{{border-collapse:collapse;width:100%;text-align:left;white-space:nowrap}}td,th{{padding:18px 15px;border-bottom:1px solid var(--line)}}
thead{{font-size:12px;color:var(--muted);background:#fafcfd}}tbody th{{font-size:17px}}small{{display:block;font-size:11px;color:var(--muted);margin-top:4px}}
.badge{{font-size:11px;font-weight:750;letter-spacing:.06em;padding:5px 10px;border-radius:20px;display:inline-block}}
.scale{{background:#e1f1e8;color:#1f6343}}.adapt{{background:#fff0d1;color:#80550b}}.hold{{background:#e6ecf5;color:#355077}}.retire{{background:#f6e2e2;color:#8c3030}}
.cards{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}article{{background:white;border:1px solid var(--line);border-radius:8px;padding:24px;scroll-margin-top:20px}}
.cardhead{{display:flex;align-items:center;justify-content:space-between}}article p,.reasons{{font-size:14px}}.reasons{{padding-left:19px;min-height:45px}}
.owner{{border-top:1px solid var(--line);padding-top:12px;color:var(--muted)}}details{{font-size:13px}}summary{{cursor:pointer;font-weight:650}}
.gates{{padding:0;list-style:none}}.gates li{{padding:7px 0;border-bottom:1px solid var(--line)}}.gates strong{{float:right}}.ok{{color:#1f6343}}.no{{color:#8c3030}}
dl{{display:grid;grid-template-columns:1fr auto;gap:6px}}dd{{margin:0}}.explain{{background:#e8eef3;padding:24px;border-radius:8px;font-size:14px}}
footer{{font-size:12px;color:var(--muted);padding:28px 0;overflow-wrap:anywhere}}button{{border:1px solid #b7c6d3;background:white;color:var(--ink);border-radius:4px;padding:7px 12px;cursor:pointer;margin:0 5px 12px 0}}
button[aria-pressed=true]{{background:var(--ink);color:white}}.filters{{margin-top:18px}}[hidden]{{display:none!important}}
@media(max-width:750px){{main{{padding:20px 14px}}header{{padding:24px}}h1{{font-size:28px}}.cards{{grid-template-columns:1fr}}}}
@media print{{body{{background:white}}main{{padding:0}}header{{background:white;color:#172c43;border:1px solid #ccc}}header p,.eyebrow{{color:#172c43}}.filters{{display:none}}article{{break-inside:avoid}}}}
</style></head><body><main><header><div class='eyebrow'>Independent portfolio demonstration</div>
<h1>AI Adoption and Scale Evidence</h1><p>One workflow. Four markets. Explainable recommendations on where to scale, adapt, hold or retire.</p></header>
<div class='notice'><strong>Synthetic data only.</strong> No employer deployment, patient information or realized financial benefit is represented.</div>
<p class='meta'>Workflow: {e(result['workflow'])} &nbsp; / &nbsp; Version {e(result['product_version'])}<br>
Observed {e(result['window_start'])} to {e(result['window_end'])} (exclusive). Evaluated {e(result['as_of'])}.</p>
<h2>Portfolio decisions</h2><div class='tablewrap'><table><thead><tr><th>Market</th><th>Recommendation</th><th>Meaningful adoption</th><th>Human accepted</th><th>Human reviewed</th><th>Net capacity value</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<h2>Decision evidence and next actions</h2><p class='meta'>Recommendations are for accountable owners. No rollout or approval is executed.</p>
<div class='filters' aria-label='Filter decision evidence'><button data-filter='ALL' aria-pressed='true'>All markets</button><button data-filter='SCALE' aria-pressed='false'>Scale</button><button data-filter='ADAPT' aria-pressed='false'>Adapt</button><button data-filter='HOLD' aria-pressed='false'>Hold</button><button data-filter='RETIRE' aria-pressed='false'>Retire</button></div>
<div class='cards'>{''.join(cards)}</div><h2>What the numbers mean</h2><div class='explain'>
<p><strong>Meaningful adoption:</strong> eligible users with at least one accepted, human-reviewed output divided by the fixed eligible cohort. A login or a generated packet does not count.</p>
<p><strong>Net capacity:</strong> manual baseline minutes credited only to accepted outputs, minus AI handling, review and rework effort across all attempts. Rejected attempts retain their costs.</p>
<p><strong>Modeled net capacity value:</strong> net hours multiplied by assumed loaded labor cost, minus token, support and enablement allocations. This is not cash savings. Price assumptions: ${e(result['cost_assumptions_usd']['input_per_million'])} / million input tokens; ${e(result['cost_assumptions_usd']['output_per_million'])} / million output tokens. Illustrative, not a vendor quote.</p>
<p><strong>Safety before scale:</strong> missing, expired, incorrectly scoped or pending readiness records force HOLD before performance criteria are considered.</p></div>
<footer><strong>Evidence boundaries</strong><ul>{notes}</ul>Policy {e(result['policy_version'])}<br>Dataset SHA-256: {e(result['dataset_sha256'])}<br>Policy SHA-256: {e(result['policy_sha256'])}<br>Created by Alihan Arica with AI-assisted implementation.</footer>
</main><script>document.querySelectorAll('[data-filter]').forEach(button=>button.addEventListener('click',()=>{{document.querySelectorAll('[data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));document.querySelectorAll('article[data-action]').forEach(card=>card.hidden=button.dataset.filter!=='ALL'&&card.dataset.action!==button.dataset.filter);}}));</script></body></html>"""
