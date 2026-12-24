/** The likelihood and impact grid for open risks, shared by the Risk Register and the Home page. */
import { esc } from "../core/formatters.js";

export const LIKELIHOOD = ["Rare", "Unlikely", "Possible", "Likely", "Almost certain"];
export const IMPACT = ["Minor", "Moderate", "Serious", "Major", "Severe"];
export const scoreTone = (score) => (score >= 15 ? "rose" : score >= 8 ? "amber" : "emerald");

export function riskMatrix(open) {
  const cell = (likelihood, impact) => {
    const risks = open.filter((r) => r.residual_likelihood === likelihood && r.residual_impact === impact);
    const tone = scoreTone(likelihood * impact);
    return `<td class="heat-${tone}" ${risks.length ? `title="${esc(risks.map((r) => `${r.id} ${r.title}`).join("\n"))}"` : ""}>${risks.length || ""}</td>`;
  };
  const unrated = open.filter((r) => !r.residual_likelihood).length;
  return `
    <table class="risk-matrix">
      <tbody>
        ${[5, 4, 3, 2, 1].map((l) => `<tr><th scope="row">${LIKELIHOOD[l - 1]}</th>${[1, 2, 3, 4, 5].map((i) => cell(l, i)).join("")}</tr>`).join("")}
        <tr class="risk-axis"><td></td>${IMPACT.map((name) => `<td>${name}</td>`).join("")}</tr>
      </tbody>
    </table>
    <div class="heat-legend">
      <span><span class="heat-key heat-emerald"></span> Low: under 8</span>
      <span><span class="heat-key heat-amber"></span> Medium: 8 to 14</span>
      <span><span class="heat-key heat-rose"></span> High: 15 or more</span>
    </div>
    ${unrated ? `<div class="muted" style="font-size:12px;margin-top:6px;">${unrated} not shown: likelihood and impact aren't rated yet.</div>` : ""}
  `;
}
