import { globSync, readFileSync, watch } from "node:fs";
import { posix as path } from "node:path";
import { fileURLToPath } from "node:url";
import type { ContentSource, SourceEntry } from "blume/sources";
import { fromMarkdown } from "mdast-util-from-markdown";
import { gfmFromMarkdown, gfmToMarkdown } from "mdast-util-gfm";
import { toMarkdown } from "mdast-util-to-markdown";
import { gfm } from "micromark-extension-gfm";

const root = new URL("../", import.meta.url);
const repo = "https://github.com/Stephanvs/gutted";
const roadmap = new URL("./content/roadmap.mdx", import.meta.url);
const sidebarOrder = new Map([
  ["README.md", 1],
  ["docs/cli.md", 2],
  ["docs/features.md", 3],
  ["docs/architecture.md", 4],
  ["docs/roadmap.md", 5],
  ["docs/README.md", 6],
]);

function route(file: string) {
  if (file === "README.md") return "/docs";
  if (file === "docs/README.md") return "/docs/feature-index";
  return "/" + file.replace(/(?:\/README)?\.md$/, "");
}

function prepareMarkdown(
  source: string,
  file: string,
  routes: Map<string, string>,
) {
  const tree = fromMarkdown(source, {
    extensions: [gfm()],
    mdastExtensions: [gfmFromMarkdown()],
  });
  function visit(node: Parameters<typeof toMarkdown>[0]) {
    if (
      node.type === "code" &&
      (node.lang === "blood" || node.lang === "pycon")
    ) {
      node.lang = "text";
    }
    if (
      (node.type === "link" ||
        node.type === "image" ||
        node.type === "definition") &&
      !/^(?:[a-z][a-z0-9+.-]*:|#|\/)/i.test(node.url)
    ) {
      const [relative, hash] = node.url.split("#", 2);
      const target = path.join(path.dirname(file), relative);
      const page =
        routes.get(target) ?? routes.get(path.join(target, "README.md"));
      node.url =
        (page ?? `${repo}/blob/main/${target}`) + (hash ? `#${hash}` : "");
    }
    if ("children" in node) node.children.forEach(visit);
  }
  visit(tree);
  return toMarkdown(tree, { extensions: [gfmToMarkdown()] }).replace(
    /^> \\\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]$/gm,
    "> [!$1]",
  );
}

export const repositoryDocs: ContentSource = {
  name: "repository",
  staged: true,
  contentRoot: fileURLToPath(root),
  async load() {
    const files = [
      "README.md",
      ...globSync("docs/**/*.md", { cwd: root })
        .map((file) => file.replaceAll("\\", "/"))
        .sort(),
    ];
    const routes = new Map(files.map((file) => [file, route(file)]));
    const entries = files.map((file): SourceEntry => {
      const source = new URL(file, root);
      let text = prepareMarkdown(readFileSync(source, "utf8"), file, routes);
      const isIntro = file === "README.md";
      const isRoadmap = file === "docs/roadmap.md";
      if (isRoadmap) {
        text = readFileSync(roadmap, "utf8").replace(
          "{/* implementation-order */}",
          () => text.replace(/^# Roadmap\r?\n\s*/, ""),
        );
      }
      const slug = routes.get(file)?.slice(1);
      const ref = isIntro
        ? "docs/index.mdx"
        : isRoadmap
          ? "docs/roadmap.mdx"
          : file;
      return {
        ref,
        slug,
        data: sidebarOrder.has(file)
          ? {
              sidebar: {
                order: sidebarOrder.get(file),
                ...(isIntro && { label: "Getting started" }),
              },
            }
          : {},
        body: { format: isIntro || isRoadmap ? "mdx" : "md", text },
        sourcePath: fileURLToPath(source),
        editUrl: `${repo}/edit/main/${file}`,
      };
    });
    return { entries, diagnostics: [] };
  },
  watch(onChange) {
    const docs = watch(
      new URL("docs/", root),
      { recursive: true },
      (_, file) => {
        if (!file || file.endsWith(".md")) onChange();
      },
    );
    const readme = watch(root, (_, file) => {
      if (file === "README.md") onChange();
    });
    const content = watch(new URL(".", roadmap), (_, file) => {
      if (!file || file === "roadmap.mdx") onChange();
    });
    return () => {
      docs.close();
      readme.close();
      content.close();
    };
  },
};
