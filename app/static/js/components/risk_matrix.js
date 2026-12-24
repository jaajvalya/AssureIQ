/** The likelihood and impact grid for open risks, shared by the Risk Register and the GRC Overview. */
import { esc } from "../core/formatters.js";

export const LIKELIHOOD = ["Rare", "Unlikely", "Possible", "Likely", "Almost certain"];
export const IMPACT = ["Minor", "Moderate", "Serious", "Major", "Severe"];
export const scoreTone = (score) => (score >= 15 ? "rose" : score >= 8 ? "amber" : "emerald");

export function riskMatrix(open) {
  const cell = (likelihood, impact) => {
    const risks = open.filter((r) => r.residual_likelihood === likelihood && r.residual_impact === impact);
    const tone = scoreTone(likelihood * impact);
    return `<td style="border:2px solid #FFFFFF;height:38px;text-align:center;background:var(--${tone}-50);color:var(--${tone}-700);">
      ${risks.length ? `<span title="${esc(risks.map((r) => `${r.id} ${r.title}`).join("\n"))}" style="font-weight:700;font-size:15px;">${risks.length}</span>` : ""}
    </td>`;
  };
  const unrated = open.filter((r) => !r.residual_likelihood).length;
  return `
    <table style="width:100%;border-collapse:collapse;table-layout:fixed;font-size:11px;">
      <tbody>
        ${[5, 4, 3, 2, 1].map((l) => `<tr><th style="width:96px;text-align:right;padding-right:8px;font-weight:500;" class="muted">${LIKELIHOOD[l - 1]}</th>${[1, 2, 3, 4, 5].map((i) => cell(l, i)).join("")}</tr>`).join("")}
        <tr><td></td>${IMPACT.map((name) => `<td class="muted" style="text-align:center;padding-top:4px;">${name}</td>`).join("")}</tr>
      </tbody>
    </table>
    ${unrated ? `<div class="muted" style="font-size:12px;margin-top:6px;">${unrated} not shown: likelihood and impact aren't rated yet.</div>` : ""}
  `;
}
