// JavaScript port of PromptTinker's offline checker and improver, for the web demo.
// It mirrors prompttinker/checker.py and prompttinker/local.py line for line.
// Data (recipes, word lists) comes from data.js, generated from the Python package.
// tests/test_web_parity.py runs this file in Node and checks it gives the same
// output as the Python code for every idea in the evaluation sets.

(function (root) {
  "use strict";
  const D = root.PT_DATA;

  const re = (src, flags) => new RegExp(src, flags || "i");
  const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const rstrip = (s, chars) => {
    let i = s.length;
    while (i > 0 && chars.includes(s[i - 1])) i--;
    return s.slice(0, i);
  };
  const tidy = (t) => t.replace(/\s+/g, " ").trim();
  const words = (t) => t.toLowerCase().match(/[A-Za-z']+/g) || [];
  const clamp = (v) => Math.max(0, Math.min(10, Math.round(v)));

  // ---------------------------------------------------------------- checker

  const C = D.checker;
  const count = (patterns, text) => patterns.filter((p) => re(p).test(text)).length;
  const ACTION = new Set(C.actionVerbs);

  function scoreClearTask(text) {
    const w = words(text);
    if (!w.length) return 0;
    let score = 2;
    if (w.slice(0, 6).some((x) => ACTION.has(x))) score += 4;
    else if (w.some((x) => ACTION.has(x))) score += 2;
    if (w.length >= 6) score += 2;
    if (w.length >= 15) score += 1;
    if (re("^\\s*(task|goal)\\s*:", "im").test(text)) score += 1;
    return clamp(score);
  }

  function scoreContext(text) {
    const hits = count(C.contextCues, text);
    const n = words(text).length;
    let score = hits * 2 + (n >= 25 ? 2 : n >= 12 ? 1 : 0);
    if (re("^\\s*(context|background|about me)\\s*:", "im").test(text)) score += 2;
    return clamp(score);
  }

  function scoreConstraints(text) {
    let score = count(C.constraintCues, text) * 2;
    if (re("^\\s*(requirements|constraints|rules)\\s*:", "im").test(text)) {
      score += 2;
      const bullets = (text.match(/^\s*[-*]\s+\S/gm) || []).length;
      score += Math.min(bullets, 4);
    }
    return clamp(score);
  }

  function scoreOutputFormat(text) {
    let score = count(C.formatCues, text) * 3;
    if (re("^\\s*(output|format|output format)\\s*:", "im").test(text)) score += 3;
    return clamp(score);
  }

  const scoreExamples = (text) => clamp(count(C.exampleCues, text) * 4);

  function scoreAmbiguity(text) {
    const lowered = " " + text.toLowerCase() + " ";
    let vague = 0;
    for (const w of C.vagueWords) vague += (lowered.match(re("\\b" + escapeRe(w) + "\\b", "g")) || []).length;
    const n = words(text).length;
    let score = 10 - vague * 2;
    if (n < 5) score -= 4;
    else if (n < 10) score -= 2;
    return clamp(score);
  }

  const SCORERS = {
    clear_task: scoreClearTask,
    context: scoreContext,
    constraints: scoreConstraints,
    output_format: scoreOutputFormat,
    examples: scoreExamples,
    ambiguity: scoreAmbiguity,
  };

  function check(prompt) {
    const text = prompt || "";
    const scores = {}, tips = {};
    for (const dim of C.dimensions) {
      scores[dim] = SCORERS[dim](text);
      if (scores[dim] < 7) tips[dim] = C.tips[dim];
    }
    const vals = Object.values(scores);
    const overall = Math.round((vals.reduce((a, b) => a + b, 0) / vals.length) * 10) / 10;
    return { overall, scores, tips };
  }

  // ---------------------------------------------------------------- recipes

  function findRecipe(text) {
    const recipes = D.recipes;
    let best = recipes[recipes.length - 1], bestKey = null;
    recipes.slice(0, -1).forEach((r, order) => {
      const found = [...text.matchAll(re(r.keywords, "gi"))];
      if (!found.length) return;
      const distinct = new Set(found.map((m) => m[0].toLowerCase())).size;
      const key = [-distinct, D.broad.includes(r.name) ? 1 : 0, found[0].index, order];
      if (!bestKey || lessThan(key, bestKey)) {
        best = r;
        bestKey = key;
      }
    });
    return best;
  }

  function lessThan(a, b) {
    for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i];
    return false;
  }

  // ---------------------------------------------------------------- local improver

  const LEADING_FILLER = /^(hey|hi|hello|yo|ok|okay|so|um+|uh+)\b[,!.\s]*/i;
  const POLITE_ASK = /^((can|could|would|will) you\s+(please\s+)?|please\s+|pls\s+|plz\s+)/i;
  const WANT_TO = /^(i want to|i need to|i'd like to|i would like to|help me( to)?|teach me( how)?( to)?)\s+/i;
  const WANT_THING = /^(i want|i need|i'd like|i would like)\s+/i;
  const GENERIC_VERB = /^(make|give|get|create|write|generate|produce|come up with|build|draft|put together|prepare|do)(\s+(me|us))?\b\s*/i;
  const ACTION_START = /^(explain|summari[sz]e|compare|plan|design|translate|rewrite|edit|review|suggest|brainstorm|list|describe|analy[sz]e|outline|convert|fix|debug|calculate|recommend|teach|find|tell|show|proofread|improve|organi[sz]e|help)\b/i;
  const QUESTION_START = /^(what|how|why|when|where|who|which|should|is|are)\b/i;
  const WEAK_QUESTION_START = /^(do|does|did|can|could|would|will)\b/i;
  const MAKE_NOUNS = /\b(plan|schedule|routine|budget|itinerary|checklist|list|outline|guide|table|quiz|flashcards|timeline)\b/i;
  const NO_ARTICLE = /^(a|an|the|my|our|your|his|her|their|this|that|these|those|some|one|two|three|\d+|each|every|all|more|any)\b/i;
  const FIRST_PERSON = /\b(me|my|i|mine|myself|us|our)\b/i;

  function fixCase(text) {
    text = text.replace(/\bi\b/g, "I").replace(/\bi'(m|d|ll|ve)\b/g, (_, s) => "I'" + s);
    return text ? text[0].toUpperCase() + text.slice(1) : text;
  }

  const articleFor = (p) => (/^[aeiou]/i.test(p) ? "an" : "a");

  function splitRequest(text) {
    text = tidy(text);
    const m = text.match(/[.!?]\s+/);
    if (!m) return [text, ""];
    const cut = m.index + 1;
    return [text.slice(0, cut), text.slice(cut).replace(/^\s+/, "")];
  }

  function rewriteTask(sentence, recipe) {
    let s = rstrip(tidy(sentence), " .!");
    const isQuestion = s.endsWith("?");
    s = rstrip(s, "?").trim();
    for (let i = 0; i < 3; i++) s = s.replace(LEADING_FILLER, "").replace(POLITE_ASK, "");
    s = s.trim();
    if (!s) return "";

    let m = s.match(WANT_TO);
    if (m) return fixCase(`Help me ${s.slice(m[0].length)}.`);

    if (QUESTION_START.test(s) || (isQuestion && WEAK_QUESTION_START.test(s))) {
      return `Answer this question: ${fixCase(s)}?`;
    }

    s = s.replace(WANT_THING, "");
    m = s.match(GENERIC_VERB);
    const hadGeneric = !!m;
    const askedForMe = !!(m && m[3]);
    if (m) {
      s = s.slice(m[0].length);
      if (m[1].toLowerCase() === "do" && s.trim()) return fixCase(`Help me with ${s.trim()}.`);
    }

    if (!hadGeneric && ACTION_START.test(s)) return fixCase(s) + ".";

    let obj = s.trim();
    if (!obj) return "";
    if (/^(it|this|that|them|these|those)\b/i.test(obj) || /^(a|an|the)$/i.test(obj)) {
      return fixCase(rstrip(sentence.trim(), " .!?")) + ".";
    }
    let verb = recipe.verb;
    if (!hadGeneric && ["Explain", "Compare", "Brainstorm", "Summarize"].includes(verb) && MAKE_NOUNS.test(obj)) {
      verb = "Create";
    }
    if (verb === "Summarize") {
      obj = obj.replace(/^(a |the )?(summary|recap|tl;?dr) of\s+/i, "");
    } else if (["Write", "Create", "Plan"].includes(verb)) {
      const first = obj.split(/\s+/)[0].toLowerCase();
      const plural = first.endsWith("s") && !first.endsWith("ss");
      if (!NO_ARTICLE.test(obj) && !plural) obj = `${articleFor(obj)} ${obj}`;
    }
    let task = `${verb} ${obj}`;
    if (askedForMe && !FIRST_PERSON.test(obj) && !/\bfor\b/i.test(obj)) task += " for me";
    return fixCase(task) + ".";
  }

  const names = (slots) => slots.map((s) => s.label[0].toLowerCase() + s.label.slice(1)).join(", ");

  // answers: optional {label: value} for missing details (the web form fills these in).
  function improveLocal(idea, answers) {
    answers = answers || {};
    const original = idea || "";
    const text = tidy(original);
    if (!text) throw new Error("Please give a prompt or idea to improve.");

    const recipe = findRecipe(text);
    const [first, rest] = splitRequest(text);
    const task = rewriteTask(first, recipe) || fixCase(first);

    const missing = [], present = [];
    for (const slot of recipe.slots) {
      if (slot.detect && re(slot.detect).test(text)) present.push(slot);
      else missing.push(slot);
    }
    const given = {};
    for (const s of missing) {
      const v = (answers[s.label] || "").trim();
      if (v) given[s.label] = v;
    }
    const filled = missing.filter((s) => s.label in given);
    const blank = missing.filter((s) => !(s.label in given));

    const lines = [recipe.role, "", `Task: ${task}`];
    if (rest) lines.push("", `Context: ${rest}`);
    if (missing.length) {
      lines.push("", `${recipe.details_heading}:`);
      for (const s of missing) lines.push(`- ${s.label}: ${given[s.label] || s.placeholder}`);
    }
    const reqs = [...recipe.requirements];
    if (blank.length) {
      reqs.push("If a detail above is still in [brackets], make a sensible assumption, state it in one line at the top, and continue.");
    }
    lines.push("", "Requirements:", ...reqs.map((r) => `- ${r}`));
    lines.push("", `Output format: ${recipe.output_format}`);
    const prompt = lines.join("\n");

    const changes = [];
    const firstClean = rstrip(tidy(first), " .!?");
    if (rstrip(task, ".").toLowerCase() !== firstClean.toLowerCase()) {
      changes.push(`Rewrote your request as a direct instruction: "${task}"`);
    }
    changes.push(`Added an expert role: "${recipe.role}"`);
    if (present.length) changes.push(`Kept details you already gave (${names(present)}).`);
    if (filled.length) changes.push(`Added your answers for ${names(filled)}.`);
    if (blank.length) {
      changes.push(`Added [blanks] for details that change the answer: ${names(blank)}. Fill them in for a better result.`);
    }
    changes.push(`Added ${recipe.requirements.length} requirements that make ${recipe.noun} better.`);
    changes.push(`Specified the output format: ${recipe.output_format}`);
    if (blank.length) changes.push("Told the AI to state its assumptions instead of guessing silently.");

    return {
      original,
      prompt,
      changes,
      open_questions: blank.map((s) => s.question),
      source: "local",
      recipe: recipe.name,
      missing: missing.map((s) => ({ label: s.label, question: s.question, placeholder: s.placeholder })),
    };
  }

  root.PromptTinker = { check, improveLocal, findRecipe, version: D.version };
})(typeof window !== "undefined" ? window : globalThis);
