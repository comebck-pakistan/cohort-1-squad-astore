import assert from "node:assert/strict";

import { normalizeMathMarkdown } from "./simple-markdown.ts";

assert.equal(normalizeMathMarkdown(String.raw`Force is \( F = ma \).`), "Force is $F = ma$.");
assert.equal(normalizeMathMarkdown("Force is ( F = ma )."), "Force is $F = ma$.");
assert.equal(
  normalizeMathMarkdown(String.raw`The relation is \( x^2 + y^2 = r^2 \).`),
  "The relation is $x^2 + y^2 = r^2$.",
);

assert.equal(
  normalizeMathMarkdown(String.raw`\[
E = mc^2
\]`),
  "$$\nE = mc^2\n$$",
);
assert.equal(normalizeMathMarkdown("[\nE = mc^2\n]"), "$$\nE = mc^2\n$$");
assert.equal(
  normalizeMathMarkdown("Already $F = ma$ and $$E = mc^2$$"),
  "Already $F = ma$ and $$E = mc^2$$",
);

const ordinaryMarkdown = `### **Big Picture**

* **Accuracy:** 42.7%
* _Revise Physics_

1. Review \`mistakes\`
2. Take a short test

> Focus on weak topics.

| Topic | Score |
| --- | --- |
| Motion | 60% |`;
assert.equal(normalizeMathMarkdown(ordinaryMarkdown), ordinaryMarkdown);

const malformed = String.raw`Unclosed math \( F = ma and $x^2 stays readable.`;
assert.equal(normalizeMathMarkdown(malformed), malformed);

console.log("Markdown math normalization tests passed");
