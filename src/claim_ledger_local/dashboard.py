from __future__ import annotations

from pathlib import Path

from jinja2 import Template


HTML = Template(
    r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Claim Ledger Local</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: #f7f8f6;
      --panel: #ffffff;
      --ink: #172019;
      --muted: #657268;
      --line: #dfe5df;
      --green: #2f8f6a;
      --blue: #3978b2;
      --amber: #b98919;
      --red: #c9574e;
    }
    @media (prefers-color-scheme: dark) {
      :root { --bg: #101512; --panel: #18201c; --ink: #edf4ef; --muted: #a9b5ae; --line: #303d35; }
    }
    * { box-sizing: border-box; }
    body { margin: 0; background: var(--bg); color: var(--ink); font: 14px/1.45 Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    main { width: min(1180px, calc(100vw - 32px)); margin: 0 auto; padding: 30px 0 42px; }
    header { display: flex; justify-content: space-between; align-items: end; gap: 18px; margin-bottom: 18px; }
    h1 { margin: 0; font-size: clamp(30px, 4vw, 50px); line-height: 1; letter-spacing: 0; }
    h2 { margin: 0 0 12px; font-size: 17px; }
    .muted { color: var(--muted); }
    .pill { display: inline-flex; border: 1px solid var(--line); border-radius: 999px; padding: 3px 10px; white-space: nowrap; }
    .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 12px; }
    .panel { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 16px; min-width: 0; }
    .metric { font-size: 29px; font-weight: 780; }
    .layout { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 12px; }
    .bars { display: grid; gap: 10px; }
    .bar { display: grid; grid-template-columns: 170px 1fr 60px; gap: 10px; align-items: center; }
    .track { height: 11px; border-radius: 999px; background: color-mix(in srgb, var(--line) 70%, transparent); overflow: hidden; }
    .fill { height: 100%; background: linear-gradient(90deg, var(--green), var(--blue)); }
    table { width: 100%; border-collapse: collapse; }
    th, td { border-bottom: 1px solid var(--line); padding: 9px 6px; text-align: left; vertical-align: top; }
    th { color: var(--muted); font-size: 12px; }
    .claim { border-left: 3px solid var(--green); border-radius: 6px; padding: 9px 10px; background: color-mix(in srgb, var(--panel) 88%, var(--line)); margin-bottom: 8px; }
    .deny { border-left-color: var(--red); }
    @media (max-width: 840px) {
      header, .layout { display: grid; grid-template-columns: 1fr; align-items: start; }
      .grid { grid-template-columns: repeat(2, 1fr); }
      .bar { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>Claim Ledger Local</h1>
      <div class="muted">Typed claims, confidence-weighted recall, ACLs, and cross-agent handoffs.</div>
    </div>
    <span class="pill">Synthetic local run</span>
  </header>

  <section class="grid">
    <div class="panel"><div class="muted">Claims</div><div class="metric">{{ summary.claims }}</div></div>
    <div class="panel"><div class="muted">Recall@5</div><div class="metric">{{ pct(summary.recall_at_5) }}</div></div>
    <div class="panel"><div class="muted">Duplicate rate</div><div class="metric">{{ pct(summary.duplicate_question_rate) }}</div></div>
    <div class="panel"><div class="muted">p95 recall</div><div class="metric">{{ summary.p95_recall_latency_ms }} ms</div></div>
  </section>

  <section class="layout">
    <div class="panel">
      <h2>Evaluation Lift</h2>
      <div class="bars">
        <div class="bar"><strong>Claim recall</strong><div class="track"><div class="fill" style="width: {{ summary.recall_at_5 * 100 }}%"></div></div><span>{{ pct(summary.recall_at_5) }}</span></div>
        <div class="bar"><strong>Raw baseline</strong><div class="track"><div class="fill" style="width: {{ summary.raw_transcript_recall_at_5 * 100 }}%"></div></div><span>{{ pct(summary.raw_transcript_recall_at_5) }}</span></div>
        <div class="bar"><strong>Ledger duplicate</strong><div class="track"><div class="fill" style="width: {{ summary.duplicate_question_rate * 100 }}%"></div></div><span>{{ pct(summary.duplicate_question_rate) }}</span></div>
        <div class="bar"><strong>Raw duplicate</strong><div class="track"><div class="fill" style="width: {{ summary.raw_duplicate_question_rate * 100 }}%"></div></div><span>{{ pct(summary.raw_duplicate_question_rate) }}</span></div>
      </div>
    </div>
    <div class="panel">
      <h2>Top Recall Results</h2>
      {% for hit in hits[:6] %}
        <div class="claim"><strong>{{ hit.claim.subject }}</strong> · {{ hit.claim.predicate }} · {{ hit.claim.object_value }} · score {{ hit.score }}</div>
      {% endfor %}
    </div>
  </section>

  <section class="layout">
    <div class="panel">
      <h2>Policy Probe</h2>
      {% for item in policy[:6] %}
        <div class="claim deny"><strong>{{ item.rule }}</strong> · {{ item.message }}</div>
      {% endfor %}
    </div>
    <div class="panel">
      <h2>Handoff Outcomes</h2>
      <table>
        <thead><tr><th>Vendor</th><th>Claims</th><th>Duplicate?</th><th>Saved</th></tr></thead>
        <tbody>
        {% for item in handoffs %}
          <tr><td>{{ item.vendor }}</td><td>{{ item.retrieved_claims }}</td><td>{{ item.ledger_duplicate_question }}</td><td>{{ item.saved_minutes }} min</td></tr>
        {% endfor %}
        </tbody>
      </table>
    </div>
  </section>
</main>
</body>
</html>"""
)


def render_dashboard(path: Path, summary, hits, policy, handoffs) -> None:
    path.write_text(
        HTML.render(
            summary=summary,
            hits=hits,
            policy=policy,
            handoffs=handoffs,
            pct=lambda value: f"{value * 100:.0f}%",
        )
    )
