// Bundle SHAHID Stage into ONE self-contained HTML file: works offline, opened straight from disk or a USB stick,
// no server, no install.
//   python stage/export.py   (writes stage/data/scenarios.js from results/demo)
//   node stage/build.mjs     (writes stage/dist/shahid-stage.html, and a copy in ui/static/ for the console's
//                             "Open in the 3D stage" button)
// Needs three.js in stage/node_modules (npm install) and an esbuild binary: the esbuild package, or the path of an
// esbuild executable in the ESBUILD environment variable. Inter and JetBrains Mono (SIL Open Font License) are
// embedded when their @fontsource-variable packages are installed; otherwise the page uses the system fonts.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const at = (...p) => join(here, ...p);
const bin = process.env.ESBUILD || at("node_modules", ".bin", process.platform === "win32" ? "esbuild.cmd" : "esbuild");
// the opening film's voice-over (stage/voice.py), when it has been recorded
const take = at("media", "intro_voice.mp3"), rec = existsSync(take) ? JSON.parse(readFileSync(at("media", "intro_voice.json"), "utf8")) : null;
mkdirSync(at("data"), { recursive: true });
writeFileSync(at("data", "voice.js"), `export const VOICE = ${rec ? JSON.stringify({ lines: rec.lines, mp3: readFileSync(take).toString("base64") }) : "null"};\n`);
const js = execFileSync(bin, [at("src", "main.js"), "--bundle", "--minify", "--format=iife", "--target=es2020",
  "--legal-comments=none", "--log-level=warning"], { cwd: here, maxBuffer: 64 * 1024 * 1024, shell: bin.endsWith(".cmd") }).toString();
const font = (pkg, file, name) => {
  const p = at("node_modules", "@fontsource-variable", pkg, "files", file);
  return existsSync(p) ? `url(data:font/woff2;base64,${readFileSync(p).toString("base64")}) format("woff2")` : `local("${name}")`;
};
const css = readFileSync(at("src", "styles.css"), "utf8")
  .replace("__INTER__", font("inter", "inter-latin-wght-normal.woff2", "Inter"))
  .replace("__MONO__", font("jetbrains-mono", "jetbrains-mono-latin-wght-normal.woff2", "JetBrains Mono"));
const html = readFileSync(at("src", "index.html"), "utf8")
  .replace("/*__CSS__*/", () => css)
  .replace("/*__JS__*/", () => js.replace(/<\/script/gi, "<\\/script"));
mkdirSync(at("dist"), { recursive: true });
writeFileSync(at("dist", "shahid-stage.html"), html);
mkdirSync(at("..", "ui", "static"), { recursive: true });
writeFileSync(at("..", "ui", "static", "shahid-stage.html"), html);
console.log(`stage/dist/shahid-stage.html and ui/static/shahid-stage.html  ${(html.length / 1024 / 1024).toFixed(1)} MB`);
