import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import { normalizeMathMarkdown, normalizeTextEntities } from "./simple-markdown.ts";

assert.equal(normalizeTextEntities("Urdu&#x20;answer"), "Urdu answer");
assert.equal(
  normalizeTextEntities("A &amp; B &lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &#39;ok&#39;"),
  String.raw`A & B \<script\>alert("x")\</script\> 'ok'`,
);
const markdownRenderer = readFileSync(
  new URL("../components/ai/MarkdownContent.tsx", import.meta.url),
  "utf8",
);
assert.doesNotMatch(markdownRenderer, /dangerouslySetInnerHTML|rehypeRaw/);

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
