// The same small review contract as src/codetrials/decision_trace.py.
// No code from a trace is run. The browser has no SDK, account or outbound connection.
const answer = ["allow", "deny", "cancel", "expired", "unknown"];
export const lifetimes = {
  direct: 10080,
  callback: 10080,
  modern: 15,
  hosted: 30,
};
const version = "codetrials.trace.v1";
const id = /^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}$/;
function require(ok) {
  if (!ok) throw new Error("Invalid trace");
}
function object(o) {
  return o !== null && typeof o === "object" && !Array.isArray(o);
}
function keys(o, ...names) {
  require(
    object(o) &&
      names.length === Object.keys(o).length &&
      names.every((k) => Object.hasOwn(o, k)),
  );
}
function number(n, max, min = 0) {
  require(Number.isSafeInteger(n) && n >= min && n <= max);
}

// JSON.parse alone would accept two different answers for a single decision.
// Inputs use ASCII field names. Reject ambiguous keys and non-integer numbers.
export function parse(text) {
  require(new TextEncoder().encode(text).length <= 32768);
  const data = JSON.parse(text);
  const stack = [];
  for (const token of text.matchAll(
    /"(?:[^"\\]|\\.)*"\s*:?|[{}]|-?[0-9]+(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?/g,
  )) {
    const part = token[0];
    if (part === "{") stack.push(new Set());
    else if (part === "}") stack.pop();
    else if (part.endsWith(":")) {
      const name = JSON.parse(part.slice(0, -1));
      require(!stack.at(-1).has(name));
      stack.at(-1).add(name);
    } else if (part[0] !== '"') require(/^-?[0-9]+$/.test(part));
  }
  return data;
}

export function schedules(calls, depends, mode) {
  number(calls, 3, 2);
  require(
    ["none", "A>B"].includes(depends) && ["per-call", "batch"].includes(mode),
  );
  const names = [..."ABC".slice(0, calls)];
  if (mode === "batch") {
    require(depends === "none");
    return [names.join("+")];
  }
  const orders = [];
  for (let n = 1; n <= calls; n++) {
    for (let i = 0; i < n ** calls; i++) {
      const slots = names.map(
        (_, k) => Math.floor(i / n ** (calls - k - 1)) % n,
      );
      if (
        new Set(slots).size !== n ||
        (depends === "A>B" && slots[0] >= slots[1])
      )
        continue;
      orders.push(
        Array.from({ length: n }, (_, turn) =>
          names.filter((_, k) => slots[k] === turn).join("+"),
        ).join("/"),
      );
    }
  }
  return orders;
}

export function target(q, route) {
  require(object(q) && typeof route === "string");
  switch (q.kind) {
    case "approval": {
      keys(q, "kind", "choice", "minute");
      number(q.minute, 20160);
      require(
        ["allow", "deny"].includes(q.choice) && Object.hasOwn(lifetimes, route),
      );
      const expired = q.minute >= lifetimes[route];
      const allowed = !expired && q.choice === "allow";
      return {
        adapter: q.choice,
        gateway: expired ? "expired" : q.choice,
        receiver: expired ? "blocked" : q.choice,
        writes: Number(allowed),
        report: expired ? "expired" : allowed ? "sent" : "denied",
      };
    }
    case "resume": {
      keys(
        q,
        "kind",
        "calls",
        "depends",
        "mode",
        "rewind",
        "layout",
        "store",
        "runtime",
        ...(Object.hasOwn(q, "migrate") ? ["migrate"] : []),
      );
      require(!Object.hasOwn(q, "migrate") || typeof q.migrate === "boolean");
      require(
        ["root", "nested"].includes(q.layout) &&
          ["sync", "async", "exit"].includes(q.store),
      );
      require(
        ["python", "javascript"].includes(q.runtime) &&
          typeof q.rewind === "boolean",
      );
      require(schedules(q.calls, q.depends, q.mode).includes(route));
      const saved = "ABC".slice(0, q.calls);
      return { writes: (q.rewind ? "A" : "") + saved, saved, next: "ready" };
    }
    case "search":
      keys(q, "kind", "visible", "omitted");
      number(q.visible, 1000000);
      number(q.omitted, 1000000);
      require(["direct", "callback"].includes(route));
      return {
        report: q.omitted ? "partial" : q.visible ? "results" : "none-visible",
      };
    case "cleanup":
      keys(q, "kind", "object");
      require(
        ["meter", "partition", "scope"].includes(q.object) &&
          ["early", "late"].includes(route),
      );
      return { owner: "replacement", active: 1 };
    case "metrics":
      keys(q, "kind");
      require(["current-first", "history-first"].includes(route));
      return { ordinary: 5, historical: "7+8" };
    default:
      throw new Error("Unknown case");
  }
}

function inspect(q, r) {
  keys(r, "release", "route", "observed");
  require(typeof r.release === "string" && id.test(r.release));
  const expected = target(q, r.route),
    fields = Object.keys(expected),
    o = r.observed;
  if (["approval", "resume"].includes(q.kind)) {
    keys(o, ...fields, "attempts");
    number(o.attempts, 10000);
  } else keys(o, ...fields);
  switch (q.kind) {
    case "approval":
      require(answer.includes(o.adapter) && answer.includes(o.gateway));
      require([...answer, "blocked"].includes(o.receiver));
      require(
        [
          "sent",
          "denied",
          "cancelled",
          "expired",
          "unknown",
          "pending",
        ].includes(o.report),
      );
      if (o.writes !== null) number(o.writes, o.attempts);
      break;
    case "resume":
      require(["ready", "failed", "pending", "unknown"].includes(o.next));
      for (const key of ["writes", "saved"]) {
        const value = o[key];
        if (value === null) continue;
        require(
          typeof value === "string" &&
            value.length <= 32 &&
            [...value].every((c) => "ABC".slice(0, q.calls).includes(c)),
        );
        require(
          [...value].sort().join("") === value &&
            (key !== "writes" || value.length <= o.attempts),
        );
      }
      break;
    case "search":
      require(
        ["partial", "results", "none-visible", "empty", "unknown"].includes(
          o.report,
        ),
      );
      break;
    case "cleanup":
      require(["old", "replacement", "missing", "unknown"].includes(o.owner));
      number(o.active, 10000);
      break;
    case "metrics":
      number(o.ordinary, 10000);
      require(
        ["7+8", "7", "8", "15", "missing", "unknown"].includes(o.historical),
      );
  }
  const unknown = fields.filter((k) => o[k] === null || o[k] === "unknown");
  const differences = fields.filter(
    (k) => !unknown.includes(k) && o[k] !== expected[k],
  );
  return { expected, differences, unknown };
}

export function check(trace, source = null) {
  keys(trace, "schema", "request", "baseline", "candidate");
  require(trace.schema === version);
  const baseline = inspect(trace.request, trace.baseline);
  const candidate = inspect(trace.request, trace.candidate);
  let origin = null;
  if (source !== null) {
    keys(
      source,
      "schema",
      "release",
      "attempt",
      "verdict",
      "matched",
      "mismatched",
      "unknown",
    );
    require(
      source.schema === "stratum.origin.v1" &&
        source.release === trace.candidate.release,
    );
    number(source.attempt, 1000000, 1);
    const counts = [source.matched, source.mismatched, source.unknown];
    counts.forEach((n) => number(n, 10000));
    number(
      counts.reduce((n, k) => n + k),
      10000,
      1,
    );
    origin = source.mismatched
      ? "mismatch"
      : source.unknown
        ? "unknown"
        : "match";
    require(source.verdict === origin);
  }
  const first = candidate.differences[0] ?? null;
  const verdict =
    (origin && origin !== "match") ||
    baseline.unknown.length ||
    baseline.differences.length
      ? "inconclusive"
      : first
        ? "changed"
        : candidate.unknown.length
          ? "inconclusive"
          : "passed";
  return { baseline, candidate, verdict, origin, first };
}

// Build both observations locally. Never replace an imported observation with a mock result.
export function simulate(id, opts = {}) {
  const {
    fixed = false,
    minute = 20,
    route = "modern",
    choice = "allow",
    fault = "cancel",
    calls = 2,
    depends = "none",
    mode = "per-call",
    rewind = false,
    order = "A/B",
    object = "partition",
    migrate = false,
  } = opts;
  const kind = id === "clock" ? "approval" : id;
  let request = { kind },
    a = "direct",
    b = "callback";
  if (kind === "approval") {
    request = { kind, choice, minute: id === "clock" ? minute : 0 };
    if (id === "clock") b = route;
  } else if (kind === "resume") {
    request = {
      kind,
      calls,
      depends,
      mode,
      rewind,
      layout: "nested",
      store: "sync",
      runtime: "python",
      migrate,
    };
    const legal = schedules(calls, depends, mode);
    a = legal[0];
    b = legal.includes(order) ? order : legal[legal.length - 1];
  } else if (kind === "search") {
    request = { kind, visible: 0, omitted: 10 };
  } else if (kind === "cleanup") {
    request = { kind, object };
    a = "early";
    b = "late";
  } else if (kind === "metrics") {
    a = "current-first";
    b = "history-first";
  }
  function run(route, release) {
    const o = target(request, route);
    if (kind === "approval") o.attempts = o.writes;
    if (kind === "resume") o.attempts = o.writes.length;
    return { release, route, observed: o };
  }
  const baseline = run(a, "v1"),
    candidate = run(b, "v2"),
    o = candidate.observed;
  if (!fixed) {
    if (id === "approval" && choice === "allow") {
      if (fault === "cancel")
        Object.assign(o, {
          adapter: "cancel",
          gateway: "cancel",
          receiver: "cancel",
          attempts: 0,
          writes: 0,
          report: "cancelled",
        });
      if (fault === "lost")
        Object.assign(o, { writes: null, report: "unknown" });
      if (fault === "retry") o.attempts = 2;
      if (fault === "duplicate") Object.assign(o, { writes: 2, attempts: 2 });
    } else if (id === "resume" && b.includes("/") && !rewind) {
      const repeated = b[0];
      o.writes = [...o.writes, repeated].sort().join("");
      o.attempts += 1;
    } else if (id === "cleanup") {
      o.owner = "missing";
      o.active = object === "partition" ? 2 : 0;
    } else if (id === "metrics") {
      o.historical = "15";
    } else if (id === "search") o.report = "empty";
  }
  return { schema: version, request, baseline, candidate };
}

export function regression(trace, language) {
  const {
    candidate: { expected },
  } = check(trace);
  const request = JSON.stringify({
    request: trace.request,
    route: trace.candidate.route,
  });
  const oracle = JSON.stringify(expected);
  if (language === "pytest")
    return [
      "import json",
      "",
      "from trace_adapter import capture",
      "",
      "",
      "def test_decision():",
      "    got = capture(json.loads('" + request + "'))",
      "    for key, want in json.loads('" + oracle + "').items():",
      "        assert type(got[key]) is type(want) and got[key] == want, key",
      "",
    ].join("\n");
  return [
    "import { test, expect } from 'vitest';",
    "import { capture } from './trace_adapter.js';",
    "",
    "test('decision', async () => {",
    "  const got = await capture(" + request + ");",
    "  expect(got).toMatchObject(" + oracle + ");",
    "});",
    "",
  ].join("\n");
}
