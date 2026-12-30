customElements.define(
  "feature-roadmap",
  class extends HTMLElement {
    #initialized = false;

    async connectedCallback() {
      if (this.#initialized) return;
      this.#initialized = true;
      const loading = this.querySelector("[data-roadmap-loading]");

      loading.hidden = false;
      loading.textContent = "Loading features…";
      try {
        const response = await fetch("/roadmap.json");
        if (!response.ok) throw new Error(`Feature data: ${response.status}`);
        const { areas, features, labels } = await response.json();
        showFeatures(this, areas, features, labels);
        loading.hidden = true;
      } catch {
        loading.textContent = "The feature table is unavailable. ";
        const link = document.createElement("a");
        link.href = "/docs/feature-index";
        link.textContent = "Browse the feature index";
        loading.append(link, ".");
      }
    }
  },
);

function showFeatures(roadmap, areas, features, labels) {
  const results = roadmap.querySelector("[data-roadmap-results]");
  const filters = results.querySelector(".roadmap-filters");
  const search = filters.querySelector("input");
  const area = filters.querySelector("[name=area]");
  const status = filters.querySelector("[name=status]");
  const count = results.querySelector("[role=status]");
  const tableRegion = results.querySelector(".roadmap-table");
  const body = tableRegion.querySelector("tbody");
  const pages = results.querySelector(".roadmap-pages");
  const [previous, next] = pages.querySelectorAll("button");
  const number = new Intl.NumberFormat(document.documentElement.lang);
  const pageSize = 25;

  areas.forEach(({ name }, index) => area.add(new Option(name, index)));
  const searchableText = features.map(({ id, name, summary }) =>
    `${id} ${name} ${summary}`.toLowerCase(),
  );
  let page = 0;
  let matches = features;

  function draw() {
    const start = page * pageSize;
    const end = Math.min(start + pageSize, matches.length);
    if (matches.length === 0) {
      count.textContent = "No matching features.";
    } else if (matches.length === 1) {
      count.textContent = "1 feature";
    } else {
      const range =
        end - start === 1
          ? number.format(end)
          : `${number.format(start + 1)}–${number.format(end)}`;
      count.textContent = `${range} of ${number.format(matches.length)} features`;
    }
    tableRegion.hidden = pages.hidden = matches.length === 0;
    body.replaceChildren(...matches.slice(start, end).map(makeRow));
    previous.disabled = page === 0;
    next.disabled = end === matches.length;
  }

  function makeRow(feature) {
    const row = document.createElement("tr");
    const name = document.createElement("th");
    name.scope = "row";
    name.textContent = feature.name;
    const summary = document.createElement("span");
    summary.textContent = feature.summary;
    name.append(summary);

    const guide = areas[feature.area];
    const link = document.createElement("a");
    link.href = guide.url;
    link.textContent = guide.name;
    const areaCell = document.createElement("td");
    areaCell.append(link);

    const badge = document.createElement("span");
    badge.className = "roadmap-status";
    badge.dataset.status = feature.status;
    badge.textContent = labels[feature.status];
    const statusCell = document.createElement("td");
    statusCell.append(badge);
    row.append(name, areaCell, statusCell);
    return row;
  }

  filters.addEventListener("input", () => {
    const query = search.value.trim().toLowerCase();
    matches = features.filter(
      (feature, index) =>
        (area.value === "" || feature.area === Number(area.value)) &&
        (!status.value || feature.status === status.value) &&
        searchableText[index].includes(query),
    );
    page = 0;
    draw();
  });
  previous.addEventListener("click", () => {
    page--;
    draw();
    if (previous.disabled) next.focus();
  });
  next.addEventListener("click", () => {
    page++;
    draw();
    if (next.disabled) previous.focus();
  });
  results.hidden = false;
  draw();
}
