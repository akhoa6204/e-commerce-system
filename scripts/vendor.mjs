// Copy thư viện JS từ node_modules vào static/vendor để Django phục vụ (không cần CDN).
import { copyFileSync, mkdirSync } from "node:fs";

const files = [
  ["node_modules/alpinejs/dist/cdn.min.js", "static/vendor/alpine.min.js"],
  ["node_modules/@alpinejs/collapse/dist/cdn.min.js", "static/vendor/alpine-collapse.min.js"],
  ["node_modules/htmx.org/dist/htmx.min.js", "static/vendor/htmx.min.js"],
];
mkdirSync("static/vendor", { recursive: true });
for (const [from, to] of files) {
  copyFileSync(from, to);
  console.log(`${from} -> ${to}`);
}
