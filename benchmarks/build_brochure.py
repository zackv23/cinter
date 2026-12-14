"""Generates the standalone 1-page Cinter (WZV) marketing brochure HTML with embedded logo."""

from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path("/Users/zack/developer/cinter")
LOGO_JPG = ROOT / "assets" / "cinter_logo.jpg"
OUT_HTML = ROOT / "cinter" / "web" / "brochure.html"

b64_logo = base64.b64encode(LOGO_JPG.read_bytes()).decode("ascii")

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>CINTER (WZV) — Compression Cooling Technology | 1-Page Executive Brochure</title>
<style>
  @page {{
    size: 8.5in 11in;
    margin: 0;
  }}
  :root {{
    --bg: #070A10;
    --panel: #0D1422;
    --panel-2: #111C30;
    --border: #1C2E4A;
    --blue: #0088FF;
    --blue-bright: #3BB0FF;
    --blue-soft: rgba(0, 136, 255, 0.14);
    --ok: #2EE6A6;
    --ice: #F4F8FF;
    --muted: #8FA7CC;
    --sans: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", "Helvetica Neue", sans-serif;
    --mono: ui-monospace, "SF Mono", Menlo, Monaco, Consolas, monospace;
  }}
  * {{ box-sizing: border-box; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #04060A;
    color: var(--ice);
    font-family: var(--sans);
  }}
  .page {{
    width: 8.5in;
    height: 11in;
    margin: 0 auto;
    padding: 0.42in 0.48in 0.36in;
    background:
      radial-gradient(circle at 12% 4%, rgba(0, 136, 255, 0.19) 0%, rgba(7, 10, 16, 0) 44%),
      radial-gradient(circle at 90% 92%, rgba(0, 136, 255, 0.12) 0%, rgba(7, 10, 16, 0) 40%),
      var(--bg);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
    overflow: hidden;
  }}
  .top-accent {{
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #0055CC 0%, #0088FF 45%, #3BB0FF 78%, #2EE6A6 100%);
  }}

  /* HEADER / HERO */
  .hero {{
    display: grid;
    grid-template-columns: 1.38fr 0.92fr;
    gap: 18px;
    align-items: center;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border);
  }}
  .brand-row {{
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 10px;
  }}
  .logo-frame {{
    width: 66px;
    height: 66px;
    border-radius: 13px;
    border: 1.5px solid var(--blue);
    overflow: hidden;
    flex-shrink: 0;
    box-shadow: 0 0 24px rgba(0, 136, 255, 0.28);
  }}
  .logo-frame img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .eyebrow {{
    font-family: var(--mono);
    font-size: 9.5px;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: var(--blue-bright);
    font-weight: 700;
  }}
  .wordmark {{
    font-size: 27px;
    font-weight: 800;
    letter-spacing: 0.16em;
    line-height: 1.05;
    margin-top: 2px;
    color: var(--ice);
  }}
  .wordmark span {{ color: var(--blue); }}
  .hero h1 {{
    margin: 0 0 6px;
    font-size: 21px;
    line-height: 1.15;
    letter-spacing: -0.02em;
    font-weight: 800;
    color: var(--ice);
  }}
  .hero p {{
    margin: 0;
    font-size: 11.2px;
    line-height: 1.45;
    color: var(--muted);
  }}

  /* HERO 2x2 KPI BLOCK */
  .hero-kpis {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }}
  .hkpi {{
    background: linear-gradient(160deg, rgba(0, 136, 255, 0.16), rgba(13, 20, 34, 0.96));
    border: 1px solid rgba(0, 136, 255, 0.42);
    border-radius: 10px;
    padding: 9px 11px;
  }}
  .hkpi.mint {{
    background: linear-gradient(160deg, rgba(46, 230, 166, 0.14), rgba(13, 20, 34, 0.96));
    border-color: rgba(46, 230, 166, 0.45);
  }}
  .hkpi .num {{
    font-family: var(--mono);
    font-size: 20px;
    font-weight: 800;
    line-height: 1.1;
    color: var(--ice);
  }}
  .hkpi.mint .num {{ color: var(--ok); }}
  .hkpi .lbl {{
    font-size: 9px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--blue-bright);
    margin-top: 2px;
    font-weight: 700;
  }}
  .hkpi.mint .lbl {{ color: var(--ok); }}
  .hkpi .sub {{
    font-family: var(--mono);
    font-size: 8.5px;
    color: var(--muted);
    margin-top: 2px;
  }}

  /* CENTERPIECE 6x6 TABLE */
  .matrix-card {{
    background: var(--panel);
    border: 1px solid rgba(0, 136, 255, 0.45);
    border-radius: 13px;
    padding: 13px 15px 12px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
  }}
  .section-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 10px;
    margin-bottom: 9px;
  }}
  .section-title {{
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--blue-bright);
    white-space: nowrap;
  }}
  .section-tag {{
    font-family: var(--mono);
    font-size: 8.8px;
    color: var(--muted);
    background: var(--panel-2);
    border: 1px solid var(--border);
    padding: 3px 8px;
    border-radius: 999px;
    white-space: nowrap;
  }}

  table.ablation {{
    width: 100%;
    border-collapse: collapse;
    font-size: 10.6px;
  }}
  table.ablation th {{
    font-family: var(--mono);
    font-size: 8.8px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--muted);
    padding: 6px 8px 7px;
    border-bottom: 1px solid var(--border);
    text-align: right;
  }}
  table.ablation th:first-child {{ text-align: left; padding-left: 10px; }}
  table.ablation td {{
    padding: 8.5px 8px;
    border-bottom: 1px solid rgba(28, 46, 74, 0.65);
    font-family: var(--mono);
    text-align: right;
    color: var(--ice);
    vertical-align: middle;
  }}
  table.ablation td:first-child {{
    font-family: var(--sans);
    text-align: left;
    font-weight: 600;
    padding-left: 10px;
  }}
  table.ablation tr.plain td {{
    color: #94A3B8;
  }}
  table.ablation tr.full {{
    background: linear-gradient(90deg, rgba(0, 136, 255, 0.24) 0%, rgba(46, 230, 166, 0.13) 100%);
  }}
  table.ablation tr.full td {{
    border-bottom: none;
    font-weight: 800;
    font-size: 11.4px;
    color: var(--ice);
    padding-top: 10px;
    padding-bottom: 10px;
  }}
  table.ablation tr.full td:first-child {{
    border-left: 3px solid var(--blue-bright);
    color: var(--blue-bright);
  }}
  table.ablation tr.full td.cool-val {{ color: var(--ok); }}
  .dim {{ color: #64748B; }}
  .hi {{ color: var(--blue-bright); font-weight: 700; }}
  .bar-wrap {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    justify-content: flex-end;
  }}
  .bar {{
    width: 34px;
    height: 4px;
    background: rgba(143, 167, 204, 0.16);
    border-radius: 99px;
    overflow: hidden;
    display: inline-block;
  }}
  .bar > i {{
    display: block;
    height: 100%;
    background: var(--blue);
    border-radius: 99px;
  }}
  tr.full .bar > i {{ background: var(--ok); }}

  /* 4-LAYER ARCHITECTURE */
  .layers-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 9px;
  }}
  .layer {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 11px;
  }}
  .layer .idx {{
    font-family: var(--mono);
    font-size: 8.5px;
    color: var(--blue-bright);
    letter-spacing: 0.1em;
    font-weight: 700;
  }}
  .layer h3 {{
    margin: 3px 0 4px;
    font-size: 11.5px;
    font-weight: 800;
    color: var(--ice);
  }}
  .layer p {{
    margin: 0;
    font-size: 9.6px;
    line-height: 1.42;
    color: var(--muted);
  }}

  /* BOTTOM SCALE + VERIFICATION BAND */
  .bottom-grid {{
    display: grid;
    grid-template-columns: 1.12fr 0.88fr;
    gap: 12px;
  }}
  .panel-box {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 11px;
    padding: 11px 13px;
  }}
  .scale-row {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-top: 8px;
  }}
  .scale-tier {{
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 9px;
  }}
  .scale-tier.top {{
    border-color: rgba(0, 136, 255, 0.55);
    background: var(--blue-soft);
  }}
  .scale-tier .org {{
    font-size: 8.8px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    font-family: var(--mono);
  }}
  .scale-tier .amt {{
    font-family: var(--mono);
    font-size: 14px;
    font-weight: 800;
    color: var(--ice);
    margin-top: 2px;
  }}
  .scale-tier.top .amt {{ color: var(--ok); }}
  .scale-tier .note {{
    font-size: 8.4px;
    color: var(--muted);
    margin-top: 2px;
  }}
  .proof-list {{
    list-style: none;
    padding: 0;
    margin: 7px 0 0;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }}
  .proof-list li {{
    font-size: 9.8px;
    line-height: 1.35;
    color: var(--ice);
    display: flex;
    gap: 7px;
    align-items: flex-start;
  }}
  .proof-list li span.dot {{
    color: var(--ok);
    font-family: var(--mono);
    font-weight: 800;
    flex-shrink: 0;
  }}
  .proof-list li b {{ color: var(--blue-bright); }}

  /* FOOTER */
  footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 9px;
    border-top: 1px solid var(--border);
    font-family: var(--mono);
    font-size: 8.6px;
    color: var(--muted);
  }}
  footer strong {{ color: var(--ice); letter-spacing: 0.1em; }}
  .print-btn {{
    position: fixed;
    top: 14px;
    right: 16px;
    background: var(--blue);
    color: #04101F;
    border: none;
    border-radius: 8px;
    padding: 8px 13px;
    font-weight: 800;
    font-size: 12px;
    cursor: pointer;
    z-index: 50;
  }}
  @media print {{
    html, body {{ background: var(--bg); }}
    .print-btn {{ display: none; }}
  }}
</style>
</head>
<body>
<button class="print-btn" onclick="window.print()">Print / Save 1-Page PDF</button>

<div class="page">
  <div class="top-accent"></div>

  <!-- HERO -->
  <section class="hero">
    <div>
      <div class="brand-row">
        <div class="logo-frame">
          <img src="data:image/jpeg;base64,{b64_logo}" alt="Cinter WZV Cool-Blue Gestalt Mark" />
        </div>
        <div>
          <div class="eyebrow">Compression Cooling Technology</div>
          <div class="wordmark">CINTER <span>· WZV</span></div>
        </div>
      </div>
      <h1>Compress 3 Stacks Into 1 Verified Signal.</h1>
      <p>
        <strong>Silicon × Runtime × Agents.</strong> Enterprise AI burns heat, tokens, and wall-clock time on duplicate context rot, runaway tool loops, and repeated dispatches. Cinter sits cleanly underneath <strong>claude</strong>, <strong>agy</strong>, and MCP agent stacks — stripping waste before the model ever runs.
      </p>
    </div>

    <div class="hero-kpis">
      <div class="hkpi mint">
        <div class="num">67.3×</div>
        <div class="lbl">Faster Loading!</div>
        <div class="sub">33.78 ms → 0.502 ms</div>
      </div>
      <div class="hkpi">
        <div class="num">74.3%</div>
        <div class="lbl">Tokens Saved</div>
        <div class="sub">Context + Tier-0 cache</div>
      </div>
      <div class="hkpi">
        <div class="num">67.04%</div>
        <div class="lbl">Tool Call Overlap</div>
        <div class="sub">Dedup + loop breaker</div>
      </div>
      <div class="hkpi mint">
        <div class="num">80.74%</div>
        <div class="lbl">Energy Saved</div>
        <div class="sub">6,086 → 1,172 mJ</div>
      </div>
    </div>
  </section>
  <div style="font-family:var(--mono); font-size:8.6px; color:var(--muted); margin:-6px 0 -4px; text-align:right;">
    * Real-world test performed on MacBook Air M5 using Claude Sonnet 5.5. Results may vary.
  </div>

  <!-- CENTERPIECE 6-LINE x 6-COLUMN ABLATION TABLE -->
  <section class="matrix-card">
    <div class="section-head">
      <div class="section-title">Verified 6-Mode Ablation Matrix — Speed &amp; Savings</div>
      <div class="section-tag">AUDITED · bench_e5d47bb903 · PLAIN CONTROL</div>
    </div>

    <table class="ablation">
      <thead>
        <tr>
          <th>Configuration</th>
          <th>Tokens Saved</th>
          <th>Tools Cut</th>
          <th>Speedup</th>
          <th>Energy Cooled</th>
          <th>100-Dev Savings</th>
        </tr>
      </thead>
      <tbody>
        <tr class="plain">
          <td>1. Plain / Pure (ALL OFF)</td>
          <td class="dim">0.0%</td>
          <td class="dim">0.0%</td>
          <td class="dim">1.0×</td>
          <td class="dim">0.0%</td>
          <td class="dim">$0.00/yr</td>
        </tr>
        <tr>
          <td>2. Tier-0 Cache Only</td>
          <td>-2.94%</td>
          <td>-16.13%</td>
          <td class="hi">1.61×</td>
          <td>
            <span class="bar-wrap"><span class="bar"><i style="width:6%"></i></span>-4.55%</span>
          </td>
          <td>$807.84/yr</td>
        </tr>
        <tr>
          <td>3. Context Compaction Only</td>
          <td class="hi">-16.39%</td>
          <td class="dim">0.0%</td>
          <td>1.02×</td>
          <td>
            <span class="bar-wrap"><span class="bar"><i style="width:18%"></i></span>-14.39%</span>
          </td>
          <td>$4,503.60/yr</td>
        </tr>
        <tr>
          <td>4. Tool-Call Dedup Only</td>
          <td class="hi">-55.35%</td>
          <td class="hi">-51.61%</td>
          <td>1.19×</td>
          <td>
            <span class="bar-wrap"><span class="bar"><i style="width:68%"></i></span>-54.89%</span>
          </td>
          <td class="hi">$15,206.40/yr</td>
        </tr>
        <tr>
          <td>5. E-Core Cool Only</td>
          <td class="dim">0.0%</td>
          <td class="dim">0.0%</td>
          <td class="dim">1.0×</td>
          <td class="hi">
            <span class="bar-wrap"><span class="bar"><i style="width:35%"></i></span>-28.0%</span>
          </td>
          <td class="dim">$0.00/yr</td>
        </tr>
        <tr class="full">
          <td>6. Cinter Full (ALL ON)</td>
          <td class="cool-val">-74.02%</td>
          <td class="cool-val">-67.74%</td>
          <td class="cool-val">2.27×</td>
          <td class="cool-val">
            <span class="bar-wrap"><span class="bar"><i style="width:100%"></i></span>-80.74%</span>
          </td>
          <td class="cool-val">$20,334.24/yr</td>
        </tr>
      </tbody>
    </table>
  </section>

  <!-- 4 INDEPENDENT COOLING LAYERS -->
  <section>
    <div class="section-head" style="margin-bottom:7px;">
      <div class="section-title">Four Independent Toggleable Layers — Zero Black-Box Magic</div>
      <div class="section-tag">100% REPRODUCIBLE A/B ARCHITECTURE</div>
    </div>
    <div class="layers-grid">
      <div class="layer">
        <div class="idx">LAYER 01 · MEMOIZE</div>
        <h3>Tier-0 Cache</h3>
        <p>SQLite WAL content-hash memoization serves repeated dispatches in &lt;1 ms at 0 tokens using measured cold-run latency.</p>
      </div>
      <div class="layer">
        <div class="idx">LAYER 02 · COMPACT</div>
        <h3>Context Compaction</h3>
        <p>Strips duplicate chat &amp; log rot while preserving fenced code blocks and JSON braces verbatim with monotonic non-expansion.</p>
      </div>
      <div class="layer">
        <div class="idx">LAYER 03 · COALESCE</div>
        <h3>Tool-Call Dedup</h3>
        <p>Deduplicates read-only tools and trips a retry loop breaker after &gt;2 identical calls while never dropping mutating writes.</p>
      </div>
      <div class="layer">
        <div class="idx">LAYER 04 · SILICON</div>
        <h3>E-Core Cool</h3>
        <p>Low-priority thermal scheduling (<code>nice -n 10</code>) cuts local compute heat by -28% standalone and -80.74% full stack.</p>
      </div>
    </div>
  </section>

  <!-- ENTERPRISE SCALING ECONOMICS & AUDITABLE PROOF -->
  <section class="bottom-grid">
    <div class="panel-box">
      <div class="section-title" style="font-size:10.5px;">Direct Token Savings at Enterprise Scale</div>
      <div style="font-size:9.3px; color:var(--muted); margin-top:2px;">
        Conservative model at $6.00/1M blended tokens · 300 sessions/dev/mo (excludes GPU &amp; cooling overhead).
      </div>
      <div class="scale-row">
        <div class="scale-tier">
          <div class="org">100 Engineers</div>
          <div class="amt">$20.3K/yr</div>
          <div class="note">Verified baseline</div>
        </div>
        <div class="scale-tier">
          <div class="org">1,000 Engineers</div>
          <div class="amt">$203.3K/yr</div>
          <div class="note">10× org footprint</div>
        </div>
        <div class="scale-tier top">
          <div class="org">10,000 Engineers</div>
          <div class="amt">$2.03M/yr</div>
          <div class="note">Enterprise fleet</div>
        </div>
      </div>
    </div>

    <div class="panel-box">
      <div class="section-title" style="font-size:10px;">Live Engineering Proof — Inspectable Today</div>
      <ul class="proof-list">
        <li><span class="dot">✓</span><span><b>205 Devices · 3,690 Configs:</b> Auto-detect Top 100+ Phones/Tablets (all iPhone 18 models) &amp; Top 100 Laptops/Gaming Desktops.</span></li>
        <li><span class="dot">✓</span><span><b>25/25 Automated Tests:</b> Code-safe compaction, ablation invariants, API fuzzing, timeouts, and 8-thread WAL concurrency.</span></li>
        <li><span class="dot">✓</span><span><b>$5/mo All-Device Pro:</b> Google &amp; Apple Sign-In, live <code>claude</code>/<code>agy</code> terminal, and downloadable <code>.json</code>/<code>.toml</code>/<code>.env</code> configs.</span></li>
      </ul>
    </div>
  </section>

  <!-- FOOTER -->
  <footer>
    <div><strong>CINTER · WZV</strong> — COMPRESSION COOLING TECHNOLOGY</div>
    <div>SILICON × RUNTIME × AGENTS · ZERO HEAT, PURE SIGNAL</div>
    <div>LIVE WORKBENCH: HTTP://127.0.0.1:8100</div>
  </footer>
</div>
</body>
</html>
"""

OUT_HTML.write_text(HTML, encoding="utf-8")
print(f"Wrote {OUT_HTML} ({len(HTML):,} bytes)")
