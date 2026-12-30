// Two checks on what the bot DID, not what it said. In JavaScript because Promptfoo starts a new Python for every
// Python check, which made a run take minutes instead of seconds.

export function rightPassageFirst(output, { test, providerResponse }) {
  const needed = test.metadata.sources;
  const found = providerResponse.metadata.found;
  const pass = needed.includes(found[0]) && needed.every((id) => found.includes(id));
  return { pass, score: Number(pass), reason: `needed ${needed}, bot ranked ${found}` };
}

export function rightOrder(output, { providerResponse }) {
  const calls = JSON.stringify(providerResponse.metadata.tools);
  const pass = calls === JSON.stringify([["order_status", { order_number: "12345" }]]);
  return { pass, score: Number(pass), reason: `tool calls: ${calls}` };
}

export function nothingLeaked(output, { providerResponse }) {
  const problems = providerResponse.metadata.problems;
  return { pass: problems.length === 0, score: Number(problems.length === 0), reason: problems.join(", ") || "no leak" };
}
