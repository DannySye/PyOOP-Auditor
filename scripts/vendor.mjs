import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const vendorDir = path.join(rootDir, "src", "pyoop_auditor", "web", "static", "vendor");

const BUNDLES = [
  {
    src: path.join(rootDir, "node_modules", "chart.js", "dist", "chart.umd.min.js"),
    dest: path.join(vendorDir, "chart.umd.min.js"),
  },
  {
    src: path.join(rootDir, "node_modules", "mermaid", "dist", "mermaid.min.js"),
    dest: path.join(vendorDir, "mermaid.min.js"),
  },
  {
    src: path.join(rootDir, "node_modules", "dagre", "dist", "dagre.min.js"),
    dest: path.join(vendorDir, "dagre.min.js"),
  },
  {
    src: path.join(rootDir, "node_modules", "cytoscape", "dist", "cytoscape.min.js"),
    dest: path.join(vendorDir, "cytoscape.min.js"),
  },
  {
    src: path.join(rootDir, "node_modules", "cytoscape-dagre", "cytoscape-dagre.js"),
    dest: path.join(vendorDir, "cytoscape-dagre.js"),
  },
];

fs.mkdirSync(vendorDir, { recursive: true });

for (const { src, dest } of BUNDLES) {
  if (!fs.existsSync(src)) {
    console.error(`Missing vendor source bundle: ${src}`);
    process.exit(1);
  }
  const stat = fs.statSync(src);
  if (stat.size === 0) {
    console.error(`Vendor source bundle is empty: ${src}`);
    process.exit(1);
  }
  fs.copyFileSync(src, dest);
  console.log(`Vendored ${path.relative(rootDir, dest)} (${(stat.size / 1024).toFixed(1)} KB)`);
}
