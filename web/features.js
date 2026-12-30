const tables = import.meta.glob("../docs/*/features.tsv", {
  eager: true,
  import: "default",
  query: "?raw",
});
const guides = import.meta.glob("../docs/*/README.md", {
  eager: true,
  import: "default",
  query: "?raw",
});

export const labels = { done: "Done", partial: "Partial", planned: "Planned" };

export function readFeatures() {
  const areas = [];
  const features = [];
  const counts = { done: 0, partial: 0, planned: 0 };
  for (const [file, text] of Object.entries(tables).sort(([a], [b]) =>
    a.localeCompare(b),
  )) {
    const guide = file.replace(/features\.tsv$/, "README.md");
    const area = areas.length;
    areas.push({
      name: guides[guide].split(/\r?\n/, 1)[0].replace(/^# /, ""),
      url: guide.replace(/^\.\./, "").replace(/\/README\.md$/, ""),
    });
    const [header, ...rows] = text.trimEnd().split(/\r?\n/);
    const columns = header.split("\t");
    const [idColumn, nameColumn, summaryColumn, statusColumn] = [
      "id",
      "feature",
      "summary",
      "status",
    ].map((column) => columns.indexOf(column));
    for (const row of rows) {
      const cells = row.split("\t");
      const status = cells[statusColumn];
      if (!Object.hasOwn(labels, status)) {
        throw new Error(`Invalid feature status in ${file}: ${row}`);
      }
      counts[status]++;
      features.push({
        id: cells[idColumn],
        name: cells[nameColumn],
        summary: cells[summaryColumn],
        status,
        area,
      });
    }
  }
  return { areas, features, labels, counts };
}
