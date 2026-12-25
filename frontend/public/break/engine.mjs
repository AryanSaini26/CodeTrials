import { cases, fixtures } from "./cases.mjs";
export function evaluate(SQL, index, data, repair) {
  const c = cases[index],
    db = new SQL.Database();
  try {
    for (const [name, cols] of Object.entries(c.tables)) {
      db.run(
        "CREATE TABLE " +
          name +
          " (" +
          Object.keys(cols)
            .map(
              (k) =>
                k +
                (k === "id"
                  ? " INTEGER PRIMARY KEY"
                  : k === "event" || k === "status"
                    ? " TEXT"
                    : " INTEGER"),
            )
            .join(",") +
          ")",
      );
    }
    const test = (rows, query) => {
      for (const [t, items] of Object.entries(rows)) {
        db.run("DELETE FROM " + t);
        for (const r of items)
          db.run("INSERT INTO " + t + " VALUES (" + r.map(() => "?").join(",") + ")", r);
      }
      db.run("PRAGMA query_only=ON");
      const stmt = db.prepare(query);
      try {
        const answer = stmt.step() ? stmt.get() : [];
        if (answer.length !== 1 || typeof answer[0] !== "number" || stmt.step())
          throw Error("Return one number. Use 0 for an empty total.");
        return { actual: answer[0], expected: c.want(rows) };
      } finally {
        stmt.free();
        db.run("PRAGMA query_only=OFF");
      }
    };
    const result = test(data, c.sql);
    if (repair === undefined) {
      if (c.slug === "retry" && result.actual !== result.expected) {
        const totals = [
          result.actual,
          test(data, "SELECT COALESCE(SUM(DISTINCT amount), 0) FROM deliveries").actual,
          test(data, "SELECT COALESCE(SUM(m), 0) FROM (SELECT MAX(amount) m FROM deliveries GROUP BY event)").actual,
        ];
        result.bonus = {
          totals,
          broken: totals.filter((n) => n !== result.expected).length,
          distinct: new Set([...totals, result.expected]).size === 4,
        };
      }
      return result;
    }
    if (!/^select\b/i.test(repair.trim()) || repair.trim().replace(/;$/, "").includes(";"))
      throw Error("Enter one SELECT statement.");
    const tests = [data, ...fixtures(index, 100)];
    for (const [i, rows] of tests.entries()) {
      const { actual, expected } = test(rows, repair);
      if (actual !== expected) return { ...result, failure: { rows, actual, expected, i } };
    }
    return { ...result, passed: tests.length };
  } finally {
    db.close();
  }
}
