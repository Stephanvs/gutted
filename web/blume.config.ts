import { copyFile } from "node:fs/promises";
import { defineConfig } from "blume";
import { custom, filesystem } from "blume/sources";
import { repositoryDocs } from "./content-source";

const docsSans = {
  name: "DM Sans",
  variants: [
    {
      src: "./node_modules/@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2",
      weight: "100..1000",
    },
  ],
};

export default defineConfig({
  title: "Gutted",
  description:
    "Gutted is an open-source reverse engineering toolkit written in Blood. Inspect compiled programs, trace functions and read decompiled code.",
  logo: { image: "/mark.svg", text: "Gutted" },
  github: { owner: "Stephanvs", repo: "gutted" },
  deployment: { site: "https://gutted.dev" },
  content: {
    sources: [
      custom(repositoryDocs),
      filesystem({
        root: "content",
        include: ["docs/**/*.mdx"],
      }),
    ],
  },
  theme: {
    mode: "dark",
    toggle: false,
    accent: "red",
    fonts: {
      display: docsSans,
      body: docsSans,
      mono: {
        name: "IBM Plex Mono",
        variants: [
          {
            src: "./node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2",
          },
        ],
      },
    },
  },
  navigation: {
    tabs: [
      { label: "Docs", path: "/docs" },
      { label: "Roadmap", path: "/docs/roadmap" },
    ],
    sidebar: [
      {
        label: "Docs",
        root: "/docs",
        items: [
          {
            label: "Using Gutted",
            items: [
              "/docs",
              "/docs/cli",
              "/docs/interface",
              "/docs/search",
              "/docs/graphs",
            ],
          },
          {
            label: "Binary analysis",
            items: [
              "/docs/loading",
              "/docs/processors",
              "/docs/disassembly",
              "/docs/analysis",
              "/docs/comparison",
            ],
          },
          {
            label: "Symbols and types",
            items: [
              "/docs/symbols",
              "/docs/signatures",
              "/docs/types",
              "/docs/languages",
            ],
          },
          {
            label: "Decompilation",
            items: [
              "/docs/decompiler",
              "/docs/decompiler/proposals",
              "/docs/decompiler/suggest-prototypes",
              "/docs/design/decompiler",
              "/docs/decompiler/targets",
            ],
          },
          {
            label: "Runtime analysis",
            items: ["/docs/debugging", "/docs/emulation", "/docs/malware"],
          },
          {
            label: "Automation and teamwork",
            items: [
              "/docs/scripting",
              "/docs/assistants",
              "/docs/collaboration",
            ],
          },
          {
            label: "Architecture and design",
            items: [
              "/docs/architecture",
              "/docs/design/workbench",
              "/docs/design/workbench-design",
            ],
          },
          {
            label: "Project status",
            items: ["/docs/roadmap", "/docs/features", "/docs/feature-index"],
          },
        ],
      },
    ],
  },
  footer: {
    copyright: "Gutted · MIT license",
    links: [{ label: "Written in Blood", href: "https://blood-lang.org/" }],
  },
  integrations: [
    {
      name: "gutted-assets",
      hooks: {
        "astro:config:setup": ({ injectRoute }) => {
          injectRoute({
            pattern: "/roadmap.json",
            entrypoint: new URL("./roadmap-data.js", import.meta.url),
          });
        },
        "astro:build:done": async ({ dir }) => {
          await Promise.all(
            [
              "@fontsource/anton",
              "@fontsource/ibm-plex-mono",
              "@fontsource-variable/dm-sans",
            ].map((pkg) =>
              copyFile(
                new URL(`./node_modules/${pkg}/LICENSE`, import.meta.url),
                new URL(`${pkg.split("/")[1]}-license.txt`, dir),
              ),
            ),
          );
        },
      },
    },
  ],
});
