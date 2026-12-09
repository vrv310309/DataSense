import { spawnSync } from "node:child_process";
import { mkdirSync, existsSync } from "node:fs";
import { resolve } from "node:path";

const root = process.cwd();
const model = resolve(root, "models/grand-observatory.forma");
const outputDir = resolve(root, "public/models");
mkdirSync(outputDir, { recursive: true });
const cli = process.platform === "win32" ? "npx.cmd" : "npx";
const args = [
  "--yes", "forma-3d@0.4.5", "eval", "--strict", "--scene",
  "--out", resolve(outputDir, "grand-observatory.glb"),
  "--render", resolve(outputDir, "grand-observatory-preview.png"),
  "--draw", resolve(outputDir, "grand-observatory-blueprint.svg"),
  model,
];
const result = spawnSync(cli, args, { cwd: root, stdio: "inherit" });
if (result.error) throw result.error;
if (result.status !== 0) process.exit(result.status ?? 1);
const required = ["grand-observatory.glb", "grand-observatory-preview.png", "grand-observatory-blueprint.svg"];
for (const name of required) {
  if (!existsSync(resolve(outputDir, name))) throw new Error(`Forma did not generate expected output: ${name}`);
}
console.log("Forma model, preview render and SVG drawing generated.");
