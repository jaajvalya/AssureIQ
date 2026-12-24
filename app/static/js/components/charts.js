/** Crisp, minimal enterprise SVG charts (white & authoritative blue palette). */
import { esc, fmtQuality } from "../core/formatters.js";

/** Circular executive posture donut gauge */
export function renderPostureGauge(score, label = "Overall Posture", size = 138) {
  const pct = Math.max(0, Math.min(100, Number(score) || 0));
  const r = 56;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - pct / 100);
  const stroke = pct >= 90 ? "#1D4ED8" : pct >= 80 ? "#D97706" : "#DC2626";
  return `
    <div style="display:flex;align-items:center;justify-content:center;">
      <svg width="${size}" height="${size}" viewBox="0 0 140 140" aria-label="${esc(label)} ${pct}%">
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

/** Compact circular ring indicator for executive KPI status cards */
export function renderMiniRing(pct, color = "#2563EB", size = 36) {
  const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
  const r = 14;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);
  return `
    <svg width="${size}" height="${size}" viewBox="0 0 36 36" aria-hidden="true" style="flex-shrink:0;">
      <circle cx="18" cy="18" r="${r}" fill="none" stroke="#F1F5F9" stroke-width="3.6" />
      <circle cx="18" cy="18" r="${r}" fill="none" stroke="${color}" stroke-width="3.6"
        stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
        stroke-linecap="round" transform="rotate(-90 18 18)" />
    </svg>
  `;
}

/** Multi-segment enterprise donut chart */
export function renderMultiDonut(segments, centerValue, centerLabel, size = 128) {
  const total = segments.reduce((sum, s) => sum + (Number(s.value) || 0), 0);
  const r = 48;
  const circ = 2 * Math.PI * r;
  let consumed = 0;

  const arcs = segments
    .filter((s) => s.value > 0)
    .map((s) => {
      const frac = s.value / Math.max(1, total);
      const len = Math.max(0, frac * circ - 2);
      const dashOffset = -consumed * circ;
      consumed += frac;
      return `
        <circle cx="64" cy="64" r="${r}" fill="none" stroke="${s.color}" stroke-width="11"
          stroke-dasharray="${len.toFixed(1)} ${(circ - len).toFixed(1)}"
          stroke-dashoffset="${dashOffset.toFixed(1)}"
          transform="rotate(-90 64 64)">
          <title>${esc(s.label)}: ${s.value}</title>
        </circle>
      `;
    })
    .join("");

  return `
    <svg width="${size}" height="${size}" viewBox="0 0 128 128" style="flex-shrink:0;" aria-label="${esc(centerLabel)} ${esc(centerValue)}">
      <circle cx="64" cy="64" r="${r}" fill="none" stroke="#F1F5F9" stroke-width="11" />
      ${arcs}
      <text x="64" y="61" text-anchor="middle" font-size="21" font-weight="700" fill="#0F172A">${esc(centerValue)}</text>
      <text x="64" y="77" text-anchor="middle" font-size="10" font-weight="600" fill="#64748B">${esc(centerLabel)}</text>
    </svg>
  `;
}

/** Executive Posture Trajectory area & line chart */
export function renderTrendAreaChart(points, target = 95) {
  if (!points || points.length < 2) return "";
  const w = 320;
  const h = 112;
  const padL = 28;
  const padR = 12;
  const padT = 14;
  const padB = 22;
  const vals = points.map((p) => Number(p.score) || 0);
  const minY = Math.max(60, Math.floor(Math.min(...vals, target) - 4));
  const maxY = Math.min(100, Math.ceil(Math.max(...vals, target) + 2));
  const spanY = Math.max(1, maxY - minY);
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const xOf = (i) => padL + (i / (points.length - 1)) * plotW;
  const yOf = (v) => padT + plotH - ((v - minY) / spanY) * plotH;

  const coords = points.map((p, i) => ({ x: xOf(i), y: yOf(Number(p.score) || 0), ...p }));
  const linePath = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L ${coords[coords.length - 1].x.toFixed(1)} ${(padT + plotH).toFixed(1)} L ${coords[0].x.toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;
  const targetY = yOf(target);

  return `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;display:block;" aria-label="Posture trajectory chart">
      <defs>
        <linearGradient id="postureAreaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#2563EB" stop-opacity="0.18" />
          <stop offset="100%" stop-color="#2563EB" stop-opacity="0.01" />
        </linearGradient>
      </defs>
      <!-- Gridlines -->
      <line x1="${padL}" y1="${padT}" x2="${w - padR}" y2="${padT}" stroke="#F1F5F9" stroke-width="1" />
      <line x1="${padL}" y1="${(padT + plotH).toFixed(1)}" x2="${w - padR}" y2="${(padT + plotH).toFixed(1)}" stroke="#E2E8F0" stroke-width="1" />
      <!-- Target Threshold -->
      <line x1="${padL}" y1="${targetY.toFixed(1)}" x2="${w - padR}" y2="${targetY.toFixed(1)}" stroke="#059669" stroke-width="1" stroke-dasharray="3 3" />
      <text x="${padL - 4}" y="${(targetY + 3).toFixed(1)}" text-anchor="end" font-size="9" font-weight="600" fill="#059669">${target}%</text>
      <text x="${padL - 4}" y="${(padT + 3).toFixed(1)}" text-anchor="end" font-size="8.5" fill="#94A3B8">${maxY}</text>
      <text x="${padL - 4}" y="${(padT + plotH).toFixed(1)}" text-anchor="end" font-size="8.5" fill="#94A3B8">${minY}</text>
      <!-- Area & Line -->
      <path d="${areaPath}" fill="url(#postureAreaGrad)" />
      <path d="${linePath}" fill="none" stroke="#1D4ED8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
      ${coords
        .map((c, idx) => {
          const isLast = idx === coords.length - 1;
          return `
            <circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${isLast ? 4 : 3}" fill="${isLast ? "#1D4ED8" : "#FFFFFF"}" stroke="#1D4ED8" stroke-width="2">
              <title>${esc(c.title || c.label)}: ${c.score}%</title>
            </circle>
            <text x="${c.x.toFixed(1)}" y="${(h - 6).toFixed(1)}" text-anchor="${idx === 0 ? "start" : isLast ? "end" : "middle"}" font-size="9" font-weight="${isLast ? "700" : "500"}" fill="${isLast ? "#1D4ED8" : "#64748B"}">${esc(c.label)}</text>
          `;
        })
        .join("")}
    </svg>
  `;
}

/** Grouped vertical bar chart comparing Current vs Target NIST CSF 2.0 Maturity Tiers (1-4) across A01-A10 */
export function renderMaturityBarChart(maturityRows) {
  if (!maturityRows || !maturityRows.length) return "";
  const w = 360;
  const h = 152;
  const padL = 26;
  const padR = 8;
  const padT = 12;
  const padB = 24;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const slotW = plotW / maturityRows.length;
  const barW = Math.min(11, (slotW - 8) / 2);

  const yOf = (tier) => padT + plotH - (tier / 4) * plotH;

  const grid = [1, 2, 3, 4]
    .map((t) => {
      const y = yOf(t);
      return `
        <line x1="${padL}" y1="${y.toFixed(1)}" x2="${w - padR}" y2="${y.toFixed(1)}" stroke="#F1F5F9" stroke-width="1" />
        <text x="${padL - 5}" y="${(y + 3).toFixed(1)}" text-anchor="end" font-size="9" fill="#94A3B8">T${t}</text>
      `;
    })
    .join("");

  const bars = maturityRows
    .map((m, i) => {
      const cx = padL + i * slotW + slotW / 2;
      const curY = yOf(m.current_tier);
      const tgtY = yOf(m.target_tier);
      const curH = padT + plotH - curY;
      const tgtH = padT + plotH - tgtY;
      const hasGap = m.current_tier < m.target_tier;
      return `
        <g>
          <title>${esc(m.area_code)} ${esc(m.area_name)}: Current Tier ${m.current_tier} / Target Tier ${m.target_tier}</title>
          <rect x="${(cx - barW - 1).toFixed(1)}" y="${curY.toFixed(1)}" width="${barW.toFixed(1)}" height="${curH.toFixed(1)}" rx="2.5" fill="${hasGap ? "#2563EB" : "#059669"}" />
          <rect x="${(cx + 1).toFixed(1)}" y="${tgtY.toFixed(1)}" width="${barW.toFixed(1)}" height="${tgtH.toFixed(1)}" rx="2.5" fill="#DBEAFE" stroke="#93C5FD" stroke-width="0.8" />
          <text x="${cx.toFixed(1)}" y="${(h - 7).toFixed(1)}" text-anchor="middle" font-size="8.8" font-weight="600" fill="#475569">${esc(m.area_code)}</text>
        </g>
      `;
    })
    .join("");

  return `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%;height:auto;display:block;" aria-label="NIST CSF 2.0 Maturity Current vs Target">
      ${grid}
      <line x1="${padL}" y1="${(padT + plotH).toFixed(1)}" x2="${w - padR}" y2="${(padT + plotH).toFixed(1)}" stroke="#E2E8F0" stroke-width="1" />
      ${bars}
    </svg>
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
          <text x="${pos.x + 12}" y="${pos.y + 51}" font-size="9.5" fill="#64748B">${esc(a.residency)} · DQ ${fmtQuality(a.dq_score)}</text>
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
