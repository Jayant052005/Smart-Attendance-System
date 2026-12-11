/**
 * Responsive Chart Container & Chart.js Defaults
 * Gracefully degrades if Chart.js is not loaded on the page.
 */

import { renderEmptyState } from "./components/feedback.js";

export const CHART_COLORS = {
  navy: "#102B63",
  primary: "#1769E8",
  present: "#10B981",
  absent: "#EF4444",
  notMarked: "#CBD5E1",
  purple: "#6D4BD1",
  teal: "#0F9F83"
};

/**
 * Creates a responsive Chart.js line/bar chart inside `container`.
 * @param {{
 *   container: HTMLElement,
 *   type?: "line"|"bar",
 *   labels: string[],
 *   datasets: Array<Record<string, any>>,
 *   ariaLabel?: string
 * }} config
 */
export function renderTrendChart({
  container,
  type = "line",
  labels = [],
  datasets = [],
  ariaLabel = "Attendance trend chart"
}) {
  if (!container) return null;

  if (!labels.length || !datasets.length) {
    renderEmptyState(container, "No chart data available for the selected range.", "bi-graph-up");
    return null;
  }

  const wrap = document.createElement("div");
  wrap.className = "sc-chart-container";

  const canvas = document.createElement("canvas");
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", ariaLabel);
  wrap.appendChild(canvas);
  container.replaceChildren(wrap);

  if (typeof window.Chart !== "function") {
    renderEmptyState(container, "Chart library unavailable.", "bi-graph-up");
    return null;
  }

  return new window.Chart(canvas.getContext("2d"), {
    type,
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            boxWidth: 12,
            usePointStyle: true
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          suggestedMax: 100,
          grid: {
            color: "#DCE6F5"
          }
        },
        x: {
          grid: {
            display: false
          }
        }
      }
    }
  });
}
