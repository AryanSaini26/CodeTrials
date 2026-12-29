import { check, parse, regression, schedules, simulate } from "./engine.js";

const $ = (id) => document.getElementById(id);
document.documentElement.classList.add(
  location.pathname.startsWith("/decision-trace") ? "local" : "deployed",
);
const pages = {
  approval: [
    "Where did the approval change?",
    "Follow a fictional email through two client routes. Nothing leaves your device.",
  ],
  clock: [
    "Is the approval still valid?",
    "Compare a seven-day service window with shorter gateway and hosted approval windows.",
  ],
  resume: [
    "Was a completed action repeated?",
    "Pause after a valid approval and an invalid edit. Resume the workflow and check the independent outbox.",
  ],
  search: [
    "Was the inbox really empty?",
    "A search returns no visible threads. Compare the result count with what the client told the user.",
  ],
  cleanup: [
    "Did the replacement survive?",
    "A worker closes an older object while its replacement takes the same key. Check which object is still registered.",
  ],
  metrics: [
    "Which samples reached the sender?",
    "Two current counts add to five. Two historical counts share a timestamp and must stay separate.",
  ],
  local: [
    "Compare local observations",
    "The reference and candidate are checked against the same request. Your data stays in this tab.",
  ],
};
const routeNames = {
  direct: "Direct",
  callback: "SDK callback",
  modern: "Gateway",
  hosted: "Hosted",
  early: "Early cleanup",
  late: "Late cleanup",
  "history-first": "History first",
  "current-first": "Current first",
};
const labels = {
  choice: "Decision",
  minute: "Delay",
  adapter: "Adapter",
  gateway: "Gateway",
  receiver: "Service",
  attempts: "Attempts",
  writes: "Outbox",
  report: "User sees",
  saved: "Saved state",
  next: "Next turn",
  visible: "Visible",
  omitted: "Omitted",
  owner: "Owner",
  active: "Active",
  ordinary: "Current sum",
  historical: "Historical",
  object: "Object",
};
const words = {
  allow: "Allow once",
  deny: "Deny",
  denied: "Denied",
  cancel: "Cancel",
  cancelled: "Cancelled",
  expired: "Expired",
  blocked: "No relay",
  sent: "Sent",
  unknown: "Unknown",
  partial: "Restricted",
  results: "Results",
  "none-visible": "None visible",
  empty: "Empty",
  pending: "Pending",
  failed: "Failed",
  ready: "Ready",
  old: "Original",
  replacement: "New object",
  missing: "Missing",
  meter: "Meter",
  scope: "Scope",
  partition: "Client",
};
const resetOptions = () => ({
  choice: "allow",
  fault: "cancel",
  fixed: false,
  minute: 20,
  route: "modern",
  calls: 2,
  mode: "per-call",
  depends: "none",
  order: "A/B",
  rewind: false,
  migrate: false,
  object: "partition",
});
let id = "approval",
  opts = resetOptions(),
  trace,
  source = null,
  local = null;
let revision = 0;
function el(tag, value, cls) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (cls) node.className = cls;
  return node;
}
function fmt(k, v) {
  if (v === null) return "Unknown";
  if (k === "minute") return v + " min";
  if (k === "writes" && typeof v === "number")
    return v === 1 ? "1 write" : v + " writes";
  if (k === "saved" || (k === "writes" && typeof v === "string"))
    return [...v].join(" · ") || "None";
  return words[v] ?? String(v);
}
function control(key, name, values, disabled = false) {
  const label = el("label");
  const select = el("select");
  select.id = "ctrl-" + key;
  for (const item of values) {
    const [v, word] = Array.isArray(item) ? item : [item, item];
    select.add(new Option(word, v, false, v === opts[key]));
  }
  select.disabled = disabled;
  select.addEventListener("change", () => {
    if (protectDraft()) {
      select.value = String(opts[key]);
      return;
    }
    opts[key] =
      typeof opts[key] === "number"
        ? Number(select.value)
        : typeof opts[key] === "boolean"
          ? select.value === "true"
          : select.value;
    if (key === "mode" && opts.mode === "batch") opts.depends = "none";
    opts.fixed = false;
    source = null;
    render(select.id);
  });
  label.append(el("span", name), select);
  $("controls").append(label);
}
function controls() {
  $("controls").replaceChildren();
  if (id === "approval") {
    control("choice", "Answer", [
      ["allow", "Allow once"],
      ["deny", "Deny"],
    ]);
    control(
      "fault",
      "Test",
      [
        ["cancel", "Lost approval"],
        ["lost", "Lost reply"],
        ["retry", "Safe retry"],
        ["duplicate", "Double send"],
      ],
      opts.choice === "deny",
    );
  } else if (id === "clock") {
    control(
      "minute",
      "Delay",
      [0, 4, 14, 15, 20, 29, 30, 10079, 10080].map((v) => [
        v,
        v === 10080 ? "7 days" : v === 10079 ? "7 days − 1 min" : v + " min",
      ]),
    );
    control("route", "Route", [
      ["modern", "Gateway · 15m"],
      ["hosted", "Hosted · 30m"],
    ]);
  } else if (id === "resume") {
    control("calls", "Calls", [2, 3]);
    control("mode", "Mode", [
      ["per-call", "Per call"],
      ["batch", "Batch"],
    ]);
    control(
      "depends",
      "Rule",
      [
        ["none", "Independent"],
        ["A>B", "A before B"],
      ],
      opts.mode === "batch",
    );
    const orders = schedules(opts.calls, opts.depends, opts.mode);
    if (!orders.includes(opts.order)) opts.order = orders.at(-1);
    control("order", "Order", orders, orders.length === 1);
    control("rewind", "Replay", [
      [false, "Resume"],
      [true, "Rewind A"],
    ]);
    control("migrate", "Checkpoint", [
      [false, "Same version"],
      [true, "v1 to v2"],
    ]);
  } else if (id === "cleanup")
    control("object", "Replace", [
      ["partition", "Partition client"],
      ["meter", "Meter"],
      ["scope", "Scope"],
    ]);
  else if (id === "search")
    $("controls").textContent = "Synthetic search · 10 withheld threads";
  else if (id === "metrics")
    $("controls").textContent =
      "Synthetic packets · ordinary 2 + 3 and historical 7, 8";
  else $("controls").textContent = "Local file · " + trace.request.kind;
}
function context(q) {
  if (q.kind === "approval") {
    if (id === "clock") {
      const modern = opts.route === "modern";
      if (modern)
        return "The example gateway expires its request state after 15 minutes. The direct service keeps its own pending form for seven days.";
      return q.minute < 4
        ? "The original hosted request waits up to four minutes."
        : q.minute < 30
          ? "The four-minute wait ended. A separate hosted approval remains valid for 30 minutes. This example resumes after a decision."
          : "The four-minute wait ended and the hosted approval expired after 30 minutes.";
    }
    return "Attempts count calls to the sender. Writes count effects independently recorded by the outbox.";
  }
  if (q.kind === "resume") {
    const count = schedules(q.calls, q.depends, q.mode).length;
    return (
      count +
      " legal " +
      (count === 1 ? "order" : "orders") +
      " · " +
      q.runtime +
      ", " +
      q.layout +
      ", " +
      q.store +
      (q.migrate ? " · candidate reads the older checkpoint" : "") +
      ". A plus groups approvals. A slash starts a new turn. " +
      (q.rewind
        ? "The reviewer requested another A."
        : "Each letter should appear once in the outbox.")
    );
  }
  if (q.kind === "search")
    return "A count of zero visible threads says nothing about messages filtered before search.";
  if (q.kind === "cleanup")
    return "Releasing a key on behalf of its old owner must preserve the new object under that key.";
  return "The two historical values must remain distinct, regardless of packet order.";
}
function table(report) {
  const q = trace.request,
    runs = [trace.baseline, trace.candidate],
    results = [report.baseline, report.candidate];
  const columns = el("tr");
  const title = el("th", "Step");
  title.scope = "col";
  columns.append(title);
  for (const r of runs) {
    const th = el("th", routeNames[r.route] || r.route);
    th.scope = "col";
    th.append(el("small", r.release));
    columns.append(th);
  }
  $("columns").replaceChildren(columns);
  const names = Object.keys(report.candidate.expected);
  if (names.includes("writes"))
    names.splice(names.indexOf("writes"), 0, "attempts");
  const fields = [
    ...Object.keys(q).filter((k) =>
      ["choice", "minute", "visible", "omitted", "object"].includes(k),
    ),
    ...names,
  ];
  const rows = fields.map((k) => {
    const tr = el("tr"),
      th = el("th", labels[k]);
    th.scope = "row";
    tr.append(th);
    runs.forEach((r, i) => {
      const result = results[i],
        td = el("td");
      const value = Object.hasOwn(q, k) ? q[k] : r.observed[k];
      const bad = result.differences.includes(k),
        unknown = result.unknown.includes(k);
      if (bad || unknown) {
        td.dataset.state = bad ? "bad" : "unknown";
        if (bad && result.differences[0] === k) td.dataset.first = "";
        td.append(
          el("span", bad ? "×" : "?", "mark"),
          el("span", bad ? "Changed. " : "Unverified. ", "sr"),
        );
      } else if (Object.hasOwn(result.expected, k)) {
        const ok = el("span", "✓", "mark");
        ok.setAttribute("aria-hidden", "true");
        td.append(ok);
      }
      td.append(document.createTextNode(fmt(k, value)));
      tr.append(td);
    });
    return tr;
  });
  $("rows").replaceChildren(...rows);
  $("context").textContent = context(q);
}
function describe(r) {
  const first = r.first,
    q = trace.request,
    c = trace.candidate.observed;
  if (r.origin && r.origin !== "match")
    return [
      "Verify the tested release",
      "Stratum could not confirm the intended build for every check. The observed values remain visible, but attribution is inconclusive.",
    ];
  if (r.baseline.differences.length || r.baseline.unknown.length)
    return [
      "Check the reference run",
      "Its observations differ from the contract or are missing. Establish a reliable control before judging the candidate.",
    ];
  if (r.verdict === "inconclusive")
    return [
      "Evidence is missing",
      "Confirm " +
        r.candidate.unknown.map((k) => labels[k].toLowerCase()).join(" and ") +
        " before trusting this result. A missing response cannot tell you if a write succeeded.",
    ];
  if (r.verdict === "passed") {
    if (q.kind === "approval" && c.report === "expired")
      return [
        "The answer expired",
        "The route rejected stale state. No message was written. A fresh decision is needed.",
      ];
    if (q.kind === "approval" && q.choice === "deny")
      return [
        "The refusal was respected",
        "Both routes delivered the refusal. The outbox stayed empty.",
      ];
    if (q.kind === "approval" && c.attempts > 1)
      return [
        "One write survived the retry",
        "Multiple calls reached the sender, but the outbox recorded the action only once.",
      ];
    if (q.kind === "resume" && q.rewind)
      return [
        "The replay was intentional",
        "The contract explicitly asks for another A. Saved state contains each completed action once.",
      ];
    return [
      "Both runs meet the contract",
      "All required observations agree with the expected outcome for their route.",
    ];
  }
  if (first === "adapter" && c.adapter === "cancel" && q.choice === "allow")
    return [
      "Approval became a cancellation",
      "The adapter returned Cancel after the user chose Allow once. The change happened before the gateway.",
    ];
  if (first === "writes" && q.kind === "resume" && id === "resume")
    return [
      "One action ran twice",
      "The saved state looks complete. Only the independent outbox reveals the duplicate " +
        trace.candidate.route[0] +
        ".",
    ];
  if (first === "writes" && q.kind === "approval" && c.writes > 1)
    return [
      "One decision, multiple writes",
      "The client may show a single success even when the outbox records multiple effects.",
    ];
  if (q.kind === "search" && q.omitted && c.report === "empty")
    return [
      "The results were incomplete",
      "The client announced an empty inbox even though the service explicitly reported withheld threads.",
    ];
  if (q.kind === "cleanup" && c.owner === "missing")
    return [
      "The new owner was removed",
      "A late cleanup operated on the key without checking which object owned it.",
    ];
  if (q.kind === "metrics" && c.historical === "15")
    return [
      "Two samples became one",
      "The total is correct, but aggregation lost the two original historical values.",
    ];
  return [
    labels[first] + " diverged",
    "This is the first observed mismatch with the expected outcome. Check earlier unknown steps before attributing a cause.",
  ];
}
function finding(report) {
  const [title, body] = describe(report);
  $("finding").dataset.verdict = report.verdict;
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.setAttribute("viewBox", "0 0 20 20");
  icon.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(icon.namespaceURI, "path");
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", 1.6);
  path.setAttribute(
    "d",
    "M10 1.5a8.5 8.5 0 1 0 .001 0 " +
      (report.verdict === "passed" ? "M5.7 10l3 3 5.6-6" : "M10 5v6m0 2v1.6"),
  );
  icon.append(path);
  $("state").replaceChildren(
    icon,
    document.createTextNode(
      { changed: "Mismatch", passed: "Passed", inconclusive: "Inconclusive" }[
        report.verdict
      ],
    ),
  );
  $("result").textContent = title;
  $("meaning").textContent = body;
  const key = report.first || report.candidate.unknown[0];
  $("expected").hidden = !key;
  $("expected").textContent = key
    ? "Expected " +
      labels[key].toLowerCase() +
      " · " +
      fmt(key, report.candidate.expected[key])
    : "";
  $("repair").hidden =
    id === "local" ||
    (source && source.verdict !== "match") ||
    (!opts.fixed && report.verdict === "passed");
  $("repair").textContent = opts.fixed
    ? "Replay original"
    : id === "approval" && opts.fault === "lost"
      ? "Confirm the outbox"
      : "Try the corrected route";
}
let applied = "";
const dirty = () => $("raw").value !== applied;
function protectDraft() {
  if (!dirty()) return false;
  $("draft-dialog").showModal();
  return true;
}
function syncEditor() {
  applied = JSON.stringify(
    source ? { trace, evidence: source } : trace,
    null,
    2,
  );
  $("raw").value = applied;
  $("edit-status").textContent = "";
}
function render(focus) {
  revision++;
  trace = id === "local" ? local : simulate(id, opts);
  const report = check(trace, source);
  $("question").textContent = pages[id][0];
  $("intro").textContent = pages[id][1];
  document
    .querySelectorAll("[data-id]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.id === id)),
    );
  controls();
  table(report);
  finding(report);
  $("mode").textContent =
    id === "local"
      ? "Local observations"
      : opts.fixed
        ? "Corrected simulation"
        : "Fictional example";
  $("provenance").textContent = source
    ? "Release " +
      source.release +
      ", attempt " +
      source.attempt +
      " · " +
      source.matched +
      " matched, " +
      source.mismatched +
      " mismatched, " +
      source.unknown +
      " unknown. The counts describe code origin only."
    : "Attach the candidate’s Stratum origin summary for release " +
      trace.candidate.release +
      ". Unverified code origin makes the comparison inconclusive.";
  $("origin-status").textContent = "";
  $("clear").hidden = !source;
  $("oracle").textContent = JSON.stringify(report.candidate.expected, null, 2);
  $("accept").checked = false;
  $("pytest").disabled = $("vitest").disabled = true;
  syncEditor();
  $("work").hidden = false;
  if (focus) $(focus)?.focus({ preventScroll: true });
}
function loadTrace(input) {
  const data = parse(input);
  const wrapper = data?.trace && !data.schema;
  const incoming = wrapper ? data.trace : data;
  const provenance = wrapper ? (data.evidence ?? null) : null;
  if (wrapper && data.origin != null && !provenance)
    throw new Error("Missing evidence");
  check(incoming, provenance);
  id = "local";
  local = incoming;
  source = provenance;
  opts = resetOptions();
  render();
}
async function read(file) {
  if (file.size > 32768) throw new Error("Large file");
  return new TextDecoder("utf-8", { fatal: true }).decode(
    await file.arrayBuffer(),
  );
}
function save(name, text) {
  const a = el("a");
  const url = URL.createObjectURL(
    new Blob([text], { type: "text/plain;charset=utf-8" }),
  );
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
const invalid =
  "Could not load this trace. Use a valid CodeTrials JSON file up to 32 KiB. The current comparison is unchanged.";
document.querySelectorAll("[data-id]").forEach((b) =>
  b.addEventListener("click", () => {
    if (protectDraft()) return;
    id = b.dataset.id;
    opts = resetOptions();
    source = local = null;
    render();
  }),
);
$("repair").onclick = () => {
  if (protectDraft()) return;
  opts.fixed = !opts.fixed;
  source = null;
  render();
};
$("reset").onclick = () => {
  if (protectDraft()) return;
  if (id === "local") id = "approval";
  opts = resetOptions();
  source = local = null;
  render();
};
$("open").onclick = () => {
  if (protectDraft()) return;
  $("file-status").textContent = "";
  $("file-dialog").showModal();
};
$("close").onclick = () => $("file-dialog").close();
$("edit").onclick = () => {
  $("file-dialog").close();
  $("editor").open = true;
  $("raw").focus();
};
$("apply").onclick = () => {
  try {
    loadTrace($("raw").value);
    $("work").scrollIntoView();
    $("reset").focus({ preventScroll: true });
  } catch {
    $("edit-status").textContent = invalid;
    $("editor").open = true;
    $("raw").focus();
  }
};
$("discard").onclick = syncEditor;
$("raw").oninput = () => {
  revision++;
  $("edit-status").textContent = dirty()
    ? "Unapplied edits. Downloads use the current comparison."
    : "";
};
$("draft-keep").onclick = () => {
  $("draft-dialog").close();
  $("editor").open = true;
  $("raw").focus();
};
$("draft-apply").onclick = () => {
  $("draft-dialog").close();
  $("apply").click();
};
$("draft-discard").onclick = () => {
  $("draft-dialog").close();
  syncEditor();
};
$("file").onchange = async (event) => {
  const file = event.target.files[0],
    current = revision;
  event.target.value = "";
  if (!file) return;
  try {
    const text = await read(file);
    if (current !== revision || dirty() || !$("file-dialog").open) return;
    loadTrace(text);
    $("file-dialog").close();
  } catch {
    $("file-status").textContent = invalid;
  }
};
$("origin").onclick = () => {
  if (!protectDraft()) $("origin-file").click();
};
$("origin-file").onchange = async (event) => {
  const file = event.target.files[0],
    current = revision;
  event.target.value = "";
  if (!file) return;
  try {
    const input = parse(await read(file));
    if (current !== revision || protectDraft()) return;
    if (!input) throw new Error("Missing origin");
    check(trace, input);
    source = input;
    render();
  } catch {
    $("origin-status").textContent =
      "Select a valid stratum.origin.v1 summary for " +
      trace.candidate.release +
      ". Current evidence was preserved.";
  }
};
$("clear").onclick = () => {
  if (protectDraft()) return;
  source = null;
  render("origin");
};
$("download").onclick = () =>
  save(
    "decision-trace.json",
    JSON.stringify(source ? { trace, evidence: source } : trace, null, 2) +
      "\n",
  );
$("accept").onchange = () => {
  $("pytest").disabled = $("vitest").disabled = !$("accept").checked;
};
for (const lang of ["pytest", "vitest"])
  $(lang).onclick = () => {
    if ($("accept").checked)
      save(
        lang === "pytest" ? "test_decision.py" : "decision.test.js",
        regression(trace, lang),
      );
  };
render();
