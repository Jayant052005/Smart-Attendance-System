/**
 * Searchable & Paginated Data Table Component
 * Renders accessible tables with client-side search, pagination, and empty state.
 */

import { renderEmptyState } from "./feedback.js";

let tableInstanceCount = 0;

/**
 * Mounts a searchable, paginated data table inside `container`.
 * @param {{
 *   container: HTMLElement,
 *   columns: Array<{ key: string, label: string, render?: (row: any) => Node|string }>,
 *   rows: Array<Record<string, any>>,
 *   pageSize?: number,
 *   searchPlaceholder?: string,
 *   emptyMessage?: string,
 *   onFilterChange?: (filteredRows: Array<Record<string, any>>) => void
 * }} config
 */
export function createDataTable({
  container,
  columns,
  rows = [],
  pageSize = 10,
  searchPlaceholder = "Search records...",
  emptyMessage = "No matching records found.",
  onFilterChange = null
}) {
  if (!container) return null;

  let query = "";
  let currentPage = 1;
  let allRows = [...rows];

  const getFilteredRows = () => {
    if (!query) return allRows;
    const q = query.toLowerCase();
    return allRows.filter((row) =>
      columns.some((col) => {
        const val = row[col.key];
        return val !== null && val !== undefined && String(val).toLowerCase().includes(q);
      })
    );
  };

  const toolbar = document.createElement("div");
  toolbar.className = "sc-table-toolbar";

  const searchGroup = document.createElement("div");
  searchGroup.className = "input-group sc-table-search";

  const searchIcon = document.createElement("span");
  searchIcon.className = "input-group-text";
  const icon = document.createElement("i");
  icon.className = "bi bi-search";
  icon.setAttribute("aria-hidden", "true");
  searchIcon.appendChild(icon);

  const searchId = `sc-table-search-${++tableInstanceCount}`;
  const searchInput = document.createElement("input");
  searchInput.id = searchId;
  searchInput.name = searchId;
  searchInput.type = "search";
  searchInput.className = "form-control sc-touch-target";
  searchInput.placeholder = searchPlaceholder;
  searchInput.setAttribute("aria-label", searchPlaceholder);

  searchGroup.append(searchIcon, searchInput);

  const countLabel = document.createElement("div");
  countLabel.className = "sc-label-muted";

  toolbar.append(searchGroup, countLabel);

  const bodyHost = document.createElement("div");
  const paginationHost = document.createElement("div");
  paginationHost.className = "sc-pagination-bar";

  container.replaceChildren(toolbar, bodyHost, paginationHost);

  const render = () => {
    const filtered = getFilteredRows();
    if (typeof onFilterChange === "function") onFilterChange(filtered);
    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (currentPage > totalPages) currentPage = totalPages;

    const startIdx = (currentPage - 1) * pageSize;
    const pageRows = filtered.slice(startIdx, startIdx + pageSize);

    countLabel.textContent = `${filtered.length} record${filtered.length === 1 ? "" : "s"}`;

    if (filtered.length === 0) {
      const msg = query && allRows.length > 0
        ? `No matching records for "${query}".`
        : emptyMessage;
      renderEmptyState(bodyHost, msg);
      paginationHost.replaceChildren();
      return;
    }

    const wrap = document.createElement("div");
    wrap.className = "sc-table-wrap";

    const table = document.createElement("table");
    table.className = "table table-hover sc-table";

    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    columns.forEach((col) => {
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = col.label;
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);

    const tbody = document.createElement("tbody");
    pageRows.forEach((row) => {
      const tr = document.createElement("tr");
      columns.forEach((col) => {
        const td = document.createElement("td");
        if (typeof col.render === "function") {
          const rendered = col.render(row);
          if (rendered instanceof Node) {
            td.appendChild(rendered);
          } else {
            td.textContent = String(rendered ?? "");
          }
        } else {
          td.textContent = String(row[col.key] ?? "—");
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });

    table.append(thead, tbody);
    wrap.appendChild(table);
    bodyHost.replaceChildren(wrap);

    // Pagination controls
    const info = document.createElement("span");
    info.className = "sc-label-muted";
    info.textContent = `Page ${currentPage} of ${totalPages}`;

    const btnGroup = document.createElement("div");
    btnGroup.className = "btn-group";
    btnGroup.setAttribute("role", "group");
    btnGroup.setAttribute("aria-label", "Table pagination");

    const prevBtn = document.createElement("button");
    prevBtn.type = "button";
    prevBtn.className = "btn btn-outline-secondary sc-touch-target";
    prevBtn.textContent = "Previous";
    prevBtn.disabled = currentPage <= 1;
    prevBtn.addEventListener("click", () => {
      currentPage -= 1;
      render();
    });

    const nextBtn = document.createElement("button");
    nextBtn.type = "button";
    nextBtn.className = "btn btn-outline-secondary sc-touch-target";
    nextBtn.textContent = "Next";
    nextBtn.disabled = currentPage >= totalPages;
    nextBtn.addEventListener("click", () => {
      currentPage += 1;
      render();
    });

    btnGroup.append(prevBtn, nextBtn);
    paginationHost.replaceChildren(info, btnGroup);
  };

  searchInput.addEventListener("input", (e) => {
    query = e.target.value.trim();
    currentPage = 1;
    render();
  });

  render();

  return {
    updateRows(nextRows) {
      allRows = [...(nextRows || [])];
      currentPage = 1;
      render();
    },
    clearSearch() {
      if (!query && !searchInput.value) return;
      query = "";
      searchInput.value = "";
      currentPage = 1;
      render();
    }
  };
}
