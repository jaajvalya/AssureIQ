/** Crisp, minimal enterprise SVG charts (white & authoritative blue palette). */
import { esc } from "../core/formatters.js";

/** Circular executive posture donut gauge */
export function renderPostureGauge(score, label = "Overall Posture") {
  const pct = Math.max(0, Math.min(100, Number(score) || 0));
  const r = 56;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - pct / 100);
  const stroke = pct >= 90 ? "#1D4ED8" : pct >= 80 ? "#D97706" : "#DC2626";
  return `
    <div style="display:flex;align-items:center;gap:20px;">
      <svg width="138" height="138" viewBox="0 0 140 140" aria-label="${esc(label)} ${pct}%">
        <circle cx="70" cy="70" r="${r}" fill="none" stroke="#EFF6FF" stroke-width="11" />
        <circle cx="70" cy="70" r="${r}" fill="none" stroke="${stroke}" stroke-width="11"
          stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
          stroke-linecap="round" transform="rotate(-90 70 70)" />
        <text x="70" y="68" text-anchor="middle" font-size="25" font-weight="700" fill="#0F172A">${pct.toFixed(1)}%</text>
        <text x="70" y="86" text-anchor="middle" font-size="10.5" font-weight="600" fill="#64748B">${esc(label)}</text>
      </svg>
    </div>
  `;
}

/** Compact inline sparkline for SP 800-55 measure time-series */
export function renderSparkline(values, status = "on_target") {
  if (!values || values.length < 2) return "";
  const w = 112;
  const h = 30;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const pts = values.map((v, i) => {
    const x = (i / (values.length - 1)) * (w - 8) + 4;
    const y = h - 4 - ((v - min) / span) * (h - 8);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const color = status === "on_target" ? "#2563EB" : status === "warning" ? "#D97706" : "#DC2626";
  const last = pts[pts.length - 1].split(",");
  return `
    <svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="overflow:visible;">
      <polyline fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="${pts.join(" ")}" />
      <circle cx="${last[0]}" cy="${last[1]}" r="3" fill="${color}" />
    </svg>
  `;
}

/** Interactive end-to-end Lineage DAG SVG (A06 & UAT-14) */
export function renderLineageDAG(assets, edges, selectedId = null) {
  const layout = {
    "AST-001": { x: 18, y: 120 },
    "AST-002": { x: 266, y: 120 },
    "AST-003": { x: 526, y: 30 },
    "AST-004": { x: 792, y: 30 },
    "AST-005": { x: 526, y: 120 },
    "AST-006": { x: 526, y: 210 },
    "AST-007": { x: 792, y: 210 },
  };
  const assetMap = Object.fromEntries(assets.map((a) => [a.id, a]));
  const boxW = 218;
  const boxH = 58;

  const edgeSvgs = edges
    .filter((e) => layout[e.source_asset_id] && layout[e.target_asset_id])
    .map((e) => {
      const s = layout[e.source_asset_id];
      const t = layout[e.target_asset_id];
      const x1 = s.x + boxW;
      const y1 = s.y + boxH / 2;
      const x2 = t.x;
      const y2 = t.y + boxH / 2;
      const cx = (x1 + x2) / 2;
      return `<path d="M ${x1} ${y1} C ${cx} ${y1}, ${cx} ${y2}, ${x2} ${y2}" fill="none" stroke="#93C5FD" stroke-width="2" marker-end="url(#arrowBlue)" />`;
    })
    .join("");

  const nodeSvgs = Object.entries(layout)
    .map(([id, pos]) => {
      const a = assetMap[id];
      if (!a) return "";
      const active = selectedId === id;
      const border = active ? "#1D4ED8" : "#CBD5E1";
      const fill = active ? "#EFF6FF" : "#FFFFFF";
      return `
        <g class="lineage-node" data-asset-id="${esc(id)}" style="cursor:pointer;">
          <rect x="${pos.x}" y="${pos.y}" width="${boxW}" height="${boxH}" rx="10" fill="${fill}" stroke="${border}" stroke-width="${active ? 2 : 1.2}" />
          <text x="${pos.x + 12}" y="${pos.y + 22}" font-size="11.2" font-weight="700" fill="#0F172A">${esc(a.name.slice(0, 30))}</text>
          <text x="${pos.x + 12}" y="${pos.y + 38}" font-size="10.5" fill="#1D4ED8" font-weight="600">${esc(a.asset_type)}</text>
          <text x="${pos.x + 12}" y="${pos.y + 51}" font-size="9.5" fill="#64748B">${esc(a.residency)} · DQ ${a.dq_score}%</text>
        </g>
      `;
    })
    .join("");

  return `
    <svg width="1028" height="292" viewBox="0 0 1028 292" style="display:block;">
      <defs>
        <marker id="arrowBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#3B82F6" />
        </marker>
      </defs>
      ${edgeSvgs}
      ${nodeSvgs}
    </svg>
  `;
}
