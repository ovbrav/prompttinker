// Runs the web port in Node for tests/test_web_parity.py.
// Reads a JSON list of ideas on stdin, prints improveLocal + check results as JSON.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ctx = { console };
ctx.window = ctx;
vm.createContext(ctx);
for (const f of ["data.js", "prompttinker.js"]) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, f), "utf8"), ctx, { filename: f });
}
const ideas = JSON.parse(fs.readFileSync(0, "utf8"));
const out = ideas.map((idea) => {
  const r = ctx.PromptTinker.improveLocal(idea);
  return {
    idea,
    recipe: r.recipe,
    prompt: r.prompt,
    changes: r.changes,
    open_questions: r.open_questions,
    check_before: ctx.PromptTinker.check(idea),
    check_after: ctx.PromptTinker.check(r.prompt),
  };
});
process.stdout.write(JSON.stringify(out));
