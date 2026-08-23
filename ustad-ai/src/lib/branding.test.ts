import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const rootRoute = readFileSync(new URL("../routes/__root.tsx", import.meta.url), "utf8");
const favicon = readFileSync(new URL("../../public/ustad-favicon.svg", import.meta.url), "utf8");

assert.match(rootRoute, /href: "\/ustad-favicon\.svg"/);
assert.doesNotMatch(rootRoute, /href: "\/favicon\.ico"/);
assert.match(favicon, /aria-label="Ustad AI"/);
assert.match(favicon, /#2563eb/);

console.log("Ustad favicon contract tests passed");
