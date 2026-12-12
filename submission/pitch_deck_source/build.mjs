// node build.mjs -> SHAHID_Pitch_Deck.html, one offline file. First: npm install
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
const win = process.platform === "win32", bin = win ? "node_modules\\.bin\\esbuild.cmd" : "node_modules/.bin/esbuild";
const js = execFileSync(bin, ["src/main.js", "--bundle", "--minify", "--format=iife", "--target=es2020", "--legal-comments=none", "--log-level=warning"], { maxBuffer: 1 << 26, shell: win }).toString();
const f = (p) => `url(data:font/woff2;base64,${readFileSync("node_modules/" + p).toString("base64")}) format("woff2")`;
const css = readFileSync("src/styles.css", "utf8")
  .replace("__INTER__", f("@fontsource-variable/inter/files/inter-latin-wght-normal.woff2"))
  .replace("__MONO__", f("@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2"))
  .replace("__BARLOW6__", f("@fontsource/barlow/files/barlow-latin-600-normal.woff2"))
  .replace("__BARLOW7__", f("@fontsource/barlow/files/barlow-latin-700-normal.woff2"));
const html = readFileSync("src/index.html", "utf8").replace("__CHART__", () => readFileSync("src/chart.jpg").toString("base64")).replace("/*__CSS__*/", () => css).replace("/*__JS__*/", () => js.replace(/<\/script/gi, "<\\/script"));
writeFileSync("SHAHID_Pitch_Deck.html", html);
console.log((html.length / 1e6).toFixed(2) + " MB");
