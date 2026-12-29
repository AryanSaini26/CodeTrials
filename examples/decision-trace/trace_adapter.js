// Synthetic client for the exported Vitest examples. All state is local to a single call.
export function capture({ request: q, route }) {
  switch (q.kind) {
    case "approval": {
      const expires = { modern: 15, hosted: 30 }[route] ?? 7 * 24 * 60;
      const answer = q.minute >= expires ? "expired" : q.choice;
      const outbox = new Set();
      let attempts = 0;
      if (answer === "allow") {
        for (let i = 0; i < 2; i++) {
          attempts++;
          outbox.add("one-fictional-draft");
        }
      }
      return {
        adapter: q.choice,
        gateway: answer,
        receiver: answer === "expired" ? "blocked" : answer,
        report: { expired: "expired", allow: "sent", deny: "denied" }[answer],
        writes: outbox.size,
        attempts,
      };
    }
    case "resume": {
      const turns = route.replaceAll("+", "").split("/");
      const pending = [...turns.pop()];
      const saved = JSON.stringify({ journal: turns.join(""), pending });
      const checkpoint = JSON.parse(saved);
      const journal = [...checkpoint.journal, ...checkpoint.pending];
      if (q.rewind) journal.push("A");
      const complete = new Set(journal);
      return {
        attempts: journal.length,
        writes: journal.sort().join(""),
        saved: [...complete].sort().join(""),
        next: complete.size === q.calls ? "ready" : "failed",
      };
    }
    case "search":
      return {
        report: q.omitted ? "partial" : q.visible ? "results" : "none-visible",
      };
    case "cleanup": {
      const old = {},
        replacement = {};
      const registry = new Map([[q.object, old]]);
      if (route === "late") registry.set(q.object, replacement);
      if (registry.get(q.object) === old) registry.delete(q.object);
      if (!registry.has(q.object)) registry.set(q.object, replacement);
      return {
        owner: registry.get(q.object) === replacement ? "replacement" : "old",
        active: registry.size,
      };
    }
    case "metrics": {
      const current = [2, 3],
        history = [7, 8];
      return {
        ordinary: current.reduce((n, v) => n + v),
        historical: history.join("+"),
      };
    }
    default:
      throw new Error("Unknown case");
  }
}
