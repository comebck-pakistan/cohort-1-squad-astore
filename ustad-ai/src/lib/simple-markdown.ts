function looksLikeMath(value: string) {
  return /\\[A-Za-z]+|[=^_]|(?:\d\s*[+*/-]\s*\d)/.test(value);
}

/**
 * remark-math understands $/$$ delimiters. Gemini also commonly emits TeX's
 * escaped parentheses/brackets, and occasionally drops the delimiter slashes.
 * Normalize only complete, math-looking pairs; malformed input stays plain text.
 */
export function normalizeMathMarkdown(markdown: string): string {
  let normalized = markdown.replace(/\\\[([\s\S]*?)\\\]/g, (_match, expression: string) => {
    return `$$\n${expression.trim()}\n$$`;
  });

  normalized = normalized.replace(/\\\(([^\n]*?)\\\)/g, (_match, expression: string) => {
    return `$${expression.trim()}$`;
  });

  normalized = normalized.replace(/^\[\s*\n([\s\S]*?)\n\]\s*$/gm, (match, expression: string) =>
    looksLikeMath(expression) ? `$$\n${expression.trim()}\n$$` : match,
  );

  normalized = normalized.replace(/\(([^()\n]+)\)/g, (match, expression: string) => {
    return looksLikeMath(expression) ? `$${expression.trim()}$` : match;
  });

  return normalized;
}
