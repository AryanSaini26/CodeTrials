import { reports, requests } from "./runs.mjs";

const el = (id) => document.getElementById(id);
const options = document.querySelectorAll("[data-case]");
const stages = document.querySelectorAll("[data-stage]");
const expenses = ["Lunch", "Taxi", "Train", "Hotel"];
const categories = ["food", null, "travel", null];
const source =
  "https://github.com/AryanSaini26/CodeTrials/blob/main/benchmarks/agent-check/";

const cases = new Map(requests.map((r) => [r.name, r]));
let current = requests[0];
let repaired = false;
let stage = "called";

function report(args) {
  if (Object.hasOwn(args, "first") && Object.hasOwn(args, "last")) return null;
  let rows = [1, 2, 3, 4].filter(
    (id) =>
      !Object.hasOwn(args, "category") || categories[id - 1] === args.category,
  );
  if (args.first) rows = rows.slice(0, args.first);
  if (args.last) rows = rows.slice(-args.last);
  return rows;
}

function item(tag, text, cls = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = cls;
  return node;
}

function drawSheet(id, rows, expected) {
  const list = el(id);
  list.replaceChildren();
  if (rows === null) {
    list.append(
      item(
        "li",
        "Rejected. Choose a first or last limit, never both.",
        "rejected",
      ),
    );
    return;
  }
  for (const [i, label] of expenses.entries()) {
    const row = item("li", "");
    const included = rows.includes(i + 1);
    const extra = included && !expected.includes(i + 1);
    row.className = !included ? "empty" : extra ? "extra" : "";
    row.append(item("i", "#" + (i + 1)));
    if (included) {
      row.append(item("span", label));
      if (extra) row.append(item("strong", "Extra"));
    } else {
      row.append(item("span", "Excluded", "sr"));
    }
    list.append(row);
  }
}

function render() {
  const approved = current.arguments;
  const restored = JSON.parse(JSON.stringify(approved));
  if (!repaired && restored.category === null) delete restored.category;
  const events = { approved, restored, called: restored };
  const selected = events[stage];
  const expected = current.expect?.rows ?? null;
  const rows = report(selected);
  const changed = JSON.stringify(rows) !== JSON.stringify(expected);
  const isFiltered = current.name === "uncategorized";

  for (const button of options) {
    button.setAttribute("aria-pressed", button.dataset.case === current.name);
  }
  for (const button of stages) {
    const k = button.dataset.stage;
    button.setAttribute("aria-pressed", k === stage);
    button.querySelector("code").textContent = JSON.stringify(events[k]);
    button.classList.toggle(
      "changed",
      k === "restored" && isFiltered && !repaired,
    );
  }
  el("mobile-value").textContent = "Arguments  " + JSON.stringify(selected);
  const inspected = stage !== "called";
  el("comparison").classList.toggle("mismatch", changed);
  const title = changed
    ? "Two extra expenses"
    : rows === null
      ? "Both limits rejected"
      : isFiltered
        ? "Only uncategorized expenses"
        : current.name === "unfiltered"
          ? "All four expenses"
          : "The first two expenses";
  let reason;
  if (changed) {
    reason =
      "The restart dropped the category filter. Lunch and the train fare now appear in the report.";
  } else if (isFiltered && stage === "approved" && !repaired) {
    reason =
      "You approved category: null. Select Restored to see where the filter disappears.";
  } else if (isFiltered) {
    reason =
      "Keeping category: null limits the report to the taxi and hotel. Both rows lack a category.";
  } else if (rows === null) {
    reason =
      "The tool receives both arguments and rejects the request as expected.";
  } else if (current.name === "first_two") {
    reason =
      "The first limit stays at 2. No last limit appears when the request resumes.";
  } else {
    reason =
      "Omitting the category field means any category. Deleting null values makes no difference here.";
  }
  el("title").textContent = title;
  el("explain").textContent = reason;
  el("selected-stage").textContent = inspected ? "Preview" : "Returned";
  el("expected-count").textContent = expected ? expected.length + " rows" : "";
  el("seen-count").textContent = rows ? rows.length + " rows" : "";
  drawSheet("expected", expected, expected);
  drawSheet("observed", rows, expected);
  el("repair").textContent = !isFiltered
    ? "Check nulls"
    : repaired
      ? "Drop nulls again"
      : "Keep explicit nulls";
  const [old, next] = repaired
    ? ["drop_null", "preserve"]
    : ["preserve", "drop_null"];
  el("command").textContent =
    'd=examples/agent-check\nuv run --frozen codetrials agent-check "$d/expenses.json" ' +
    String.fromCharCode(92) +
    '\n  --old "$d/' +
    old +
    '.py" --new "$d/' +
    next +
    '.py" --json';
  el("copy-status").textContent = "";
}

function setView() {
  history.replaceState(
    null,
    "",
    "#" + current.name + (repaired ? "-fixed" : ""),
  );
  render();
}

function loadView() {
  const state = location.hash.slice(1);
  if (state && !cases.has(state.replace(/-fixed$/, ""))) return;
  current = cases.get(state.replace(/-fixed$/, "")) ?? requests[0];
  repaired = state.endsWith("-fixed");
  stage = "called";
  render();
}

for (const button of options)
  button.addEventListener("click", () => {
    current = cases.get(button.dataset.case);
    stage = "called";
    setView();
  });
for (const button of stages)
  button.addEventListener("click", () => {
    stage = button.dataset.stage;
    render();
  });
el("repair").addEventListener("click", () => {
  if (current.name !== "uncategorized") current = requests[0];
  else repaired = !repaired;
  stage = "called";
  setView();
});
el("reset").addEventListener("click", () => {
  current = requests[0];
  repaired = false;
  stage = "called";
  setView();
});
el("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(el("command").textContent);
    el("copy-status").textContent = "Command copied.";
  } catch {
    const selection = window.getSelection();
    selection?.selectAllChildren(el("command"));
    el("copy-status").textContent =
      "Command selected. Use your browser’s Copy action.";
  }
});

const context = {
  agents: [
    "A scripted model requests rows from an in-memory MCP server. Version 0.28.0 could not express three requests under strict conversion. Version 0.29.0 preserved their approved and restored arguments. The filtered tool requires a nullable category.",
    "https://github.com/openai/openai-agents-python/pull/6830",
    "Agents SDK fix",
  ],
  "fastmcp-regression": [
    "An email needs an inbox and a desk delivery needs a room. The 3.4.3 FastAPI conversion advertised both incomplete requests. Native tools and the underlying API still rejected them.",
    "https://github.com/PrefectHQ/fastmcp/issues/7775",
    "FastMCP issue",
  ],
  "fastmcp-fix": [
    "Version 4.2.12 kept both required fields in the converted schema. The complete email and desk examples worked in both versions.",
    "https://github.com/PrefectHQ/fastmcp/pull/7776",
    "FastMCP fix",
  ],
  stratum: [
    "Same Stratum installation on both sides. Direct and MCP lookups on 25 synthetic symbols agreed. An omitted limit and an explicit 20 returned the same first 20 names. A limit of 5 returned their first five.",
    "https://github.com/AryanSaini26/CodeTrials/blob/main/examples/agent-check/symbols.py",
    "Search adapter",
  ],
};
const labels = {
  passed: "Passed",
  repaired: "Repaired",
  regressed: "Regressed",
  still_failing: "Still failing",
};
const known = new Set([
  "schema",
  "approved",
  "restored",
  "call_count",
  "arguments",
  "outcome",
]);
let localReport;

function valid(data) {
  const stagesOk = (arr) =>
    Array.isArray(arr) &&
    arr.length <= known.size &&
    arr.every((step) => known.has(step)) &&
    new Set(arr).size === arr.length;
  if (
    data?.format !== "codetrials.agent-check.v1" ||
    !Array.isArray(data.requests) ||
    !Number.isInteger(data.repeats) ||
    data.repeats < 2 ||
    data.repeats > 10 ||
    data.requests.length < 1 ||
    data.requests.length > 64
  )
    return false;
  const ids = new Set();
  for (const row of data.requests) {
    if (
      typeof row?.name !== "string" ||
      !/^[a-z][a-z0-9_]{0,47}$/.test(row.name) ||
      ids.has(row.name) ||
      !stagesOk(row.old) ||
      !stagesOk(row.new)
    )
      return false;
    ids.add(row.name);
    const status = row.new.length
      ? row.old.length
        ? "still_failing"
        : "regressed"
      : row.old.length
        ? "repaired"
        : "passed";
    if (row.status !== status) return false;
  }
  return (
    data.status ===
    (data.requests.some((row) => row.new.length) ? "failed" : "passed")
  );
}

function showReport() {
  const key = el("runs").value;
  const local = key === "local";
  const data = local ? localReport : reports[key];
  el("matrix").replaceChildren();
  for (const row of data.requests) {
    const tr = document.createElement("tr");
    const name = item("th", row.name.replaceAll("_", " "));
    name.scope = "row";
    tr.append(name);
    for (const side of [row.old, row.new]) {
      tr.append(
        item(
          "td",
          side.length ? side.join(", ").replaceAll("_", " ") : "Matched",
          side.length ? "bad" : "",
        ),
      );
    }
    tr.append(item("td", labels[row.status], row.new.length ? "bad" : "good"));
    el("matrix").append(tr);
  }
  el("report-detail").textContent = local
    ? "Your local report. This view checks the verdicts for consistency. It does not run the adapters."
    : context[key][0];
  el("caption").textContent =
    data.requests.length +
    " requests · " +
    data.repeats +
    " fresh workers per side · " +
    (data.status === "passed" ? "Candidate passed" : "Candidate failed");
  el("evidence").parentElement.hidden = local;
  if (!local) {
    el("evidence").href = source + key + ".json";
    el("source").href = context[key][1];
    el("source").textContent = context[key][2];
  }
}

el("file").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (file.size > 262144) throw new Error();
    const data = JSON.parse(await file.text());
    if (!valid(data)) throw new Error();
    localReport = data;
    if (!el("runs").querySelector('[value="local"]'))
      el("runs").add(new Option("Your local report", "local"));
    el("runs").value = "local";
    showReport();
    el("file-status").textContent = "";
  } catch {
    el("file-status").textContent =
      "Could not load this file. Choose a completed agent-check JSON report under 256 KiB. The previous report is still shown.";
  } finally {
    event.target.value = "";
  }
});
el("runs").addEventListener("change", showReport);
window.addEventListener("hashchange", loadView);
render();
loadView();
showReport();
el("examples").hidden = false;
