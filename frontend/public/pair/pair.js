(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const data = window.sketchReplay;
  if (!data) {
    $("error").hidden = false;
    return;
  }
  const names = ["Base", "#105", "#106", "Both"];
  const namesLong = ["Base", "#105 only", "#106 only", "Both patches"];
  const labels = ["Summary", "Stored", "Decoded"];
  const source = "https://github.com/DataDog/sketches-go/commit/";
  const num = n => String(Number(n.toFixed(4))).replace("-", "−");
  const close = (x, y) => Math.abs(x - y) <= 1e-12;
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  function inspect([scale, zero, ...values]) {
    const total = 3 + zero;
    const expected = scale === 0 ? [0, total, 0] : scale < 0 ? [1, zero, 2] : [2, zero, 1];
    const results = values.map(([summary, stored, plain]) => {
      const decoded = Array.isArray(plain);
      const signs = decoded ? plain.slice(1) : [];
      const correct = [
        close(summary, total),
        close(stored, total),
        decoded && close(plain[0], total) && expected.every((n, i) => close(n, signs[i])),
      ];
      return {
        correct, signs, decoded, first: correct.indexOf(false),
        displayed: [num(summary), num(stored), decoded ? num(plain[0]) : "Error"],
        raw: [summary, stored, plain],
      };
    });
    return { scale, zero, total, expected, results };
  }

  const rows = data.rows.map(inspect);
  const presets = ["base", "105", "106", "both"];
  const query = new URLSearchParams(location.search);
  const unique = name => query.getAll(name).length === 1 ? query.get(name) : null;
  const preset = unique("build");
  const weightKey = v => v === Math.PI ? "pi" : String(v);
  let active = presets.includes(preset) ? presets.indexOf(preset) : 1;
  const scale = rows.find(r => String(r.scale) === unique("scale"))?.scale ?? rows[0].scale;
  const zero = rows.find(r => weightKey(r.zero) === unique("weight"))?.zero ?? rows[0].zero;
  let row = rows.find(r => r.scale === scale && r.zero === zero) ?? rows[0];
  const matchCount = i => rows.filter(r => r.results[i].first === -1).length;
  const switches = [];
  for (const key of ["scale", "weight"]) {
    const property = key === "scale" ? "scale" : "zero";
    for (const n of new Set(rows.map(r => r[property]))) {
      const b = el("button", n === Math.PI ? "π" : num(n));
      b.onclick = () => {
        const target = { ...row, [property]: n };
        row = rows.find(r => r.scale === target.scale && r.zero === target.zero);
        render();
      };
      $(key).append(b);
      switches.push(() => b.setAttribute("aria-pressed", String(row[property] === n)));
    }
  }
  const revisions = names.map((name, i) => {
    const tr = el("tr"), th = el("th"), b = el("button", name);
    th.scope = "row";
    b.setAttribute("aria-label", "Inspect " + namesLong[i]);
    b.onclick = () => {
      active = i;
      render();
    };
    th.append(b);
    tr.append(th, el("td"), el("td"), el("td"));
    $("results").append(tr);
    const count = matchCount(i);
    const bar = el("div"), track = el("span"), fill = el("i");
    fill.style.width = (100 * count / rows.length) + "%";
    track.append(fill);
    bar.append(el("b", name), track, el("strong", count + " / " + rows.length));
    $("totals").append(bar);
    const li = el("li", namesLong[i] + " · ");
    if (i < 3) {
      const link = el("a", data.commits[i].slice(0, 8));
      link.href = source + data.commits[i];
      li.append(link, " · ");
    }
    li.append("ddsketch.go SHA-256 ", el("code", data.sources[i]));
    $("pins").append(li);
    return {tr, b};
  });

  function explain(r) {
    const name = active === 3 ? "Both patches" : names[active];
    const expected = num(row.total);
    if (r.first === 1) {
      const consequence = r.decoded
        ? "Decoding succeeds but returns only " + r.displayed[2] + "."
        : "Decoding also fails.";
      return [name + " lost weight during rescaling",
        "The summary says " + expected + ", but the stored weight is " + r.displayed[1] + ". " + consequence];
    }
    if (r.first === 2) return [name + " failed at decoding",
      "The stored weight is correct. The plain reader cannot read the exact count."];
    const operation = row.scale === 0 ? "All weight moves to zero."
      : row.scale < 0 ? "The negative and positive weights swap sides." : "Scaling keeps both signs.";
    return [name + " kept all " + expected, operation + " All three buckets match."];
  }
  function render() {
    switches.forEach(update => update());
    if (location.protocol.startsWith("http")) {
      const state = new URLSearchParams({build:presets[active],scale:String(row.scale),weight:weightKey(row.zero)});
      history.replaceState(null, "", location.pathname + "?" + state + location.hash);
    }
    const weights = row.scale < 0 ? "−3 becomes 6 twice. 7 becomes −14 once."
      : row.scale === 0 ? "All three values move to zero."
      : "−3 becomes " + num(-3 * row.scale) + " twice. 7 becomes " + num(7 * row.scale) + " once.";
    $("batch").replaceChildren(el("strong", "Scale " + num(row.scale) + ". "), weights +
      " Zero starts at weight " + (row.zero === Math.PI ? "π" : num(row.zero)) + ". Total " + num(row.total) + ".");
    revisions.forEach(({tr, b}, i) => {
      const res = row.results[i];
      b.setAttribute("aria-pressed", String(i === active));
      tr.toggleAttribute("data-selected", i === active);
      res.displayed.forEach((value, j) => {
        const cell = tr.cells[j+1];
        cell.replaceChildren(el("span", value, res.correct[j] ? (j===2 ? "keep" : "") : "wrong"));
        cell.setAttribute("aria-label", labels[j] + " " + value + (res.correct[j] ? ", correct" : ", mismatch"));
      });
    });
    const res = row.results[active];
    const [title, explanation] = explain(res);
    $("finding").textContent = title;
    $("meaning").textContent = explanation;
    $("buckets").replaceChildren();
    for (const [key, vals] of [["Expected", row.expected], ["Decoded", res.signs]]) {
      const tr = el("tr"), th = el("th", key);
      th.scope = "row";
      tr.append(th);
      row.expected.forEach((n, i) => tr.append(el("td", vals[i] === undefined ? "—" : num(vals[i]),
        vals[i] !== undefined && !close(n, vals[i]) ? "wrong" : "")));
      $("buckets").append(tr);
    }
    $("decode").textContent = res.decoded ? "" : "Reader error · " + res.raw[2];
  }
  function save(filename, text) {
    const a = el("a");
    const url = URL.createObjectURL(new Blob([text], {type:"text/plain;charset=utf-8"}));
    a.href = url;
    a.download = filename;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }
  $("test").onclick = () => save("weighted_test.go", data.test);
  $("note").onclick = () => {
    const lines = [
      "# Datadog sketches-go · paired replay", "",
      "Scale " + row.scale + ", zero weight " + row.zero + ". Values -3 and 7 carry weights 2 and 1.",
      "Expected total " + row.total + ". Expected negative, zero, positive weights " + row.expected.join(", ") + ".", "",
      "| Revision | Summary | Stored | Plain total and sign buckets, or error | First difference | Correct inputs |",
      "| --- | --- | --- | --- | --- | --- |",
    ];
    row.results.forEach((r, i) => lines.push("| " + [namesLong[i], ...r.raw,
      labels[r.first] || "None", matchCount(i) + "/12"].join(" | ") + " |"));
    lines.push("", "Each input ran three times. Absolute tolerance 1e-12. Linux x86-64, Go 1.26.12.", "");
    data.commits.forEach((sha, i) => lines.push("- [" + namesLong[i] + "](" + source + sha + ")"));
    lines.push("", "https://github.com/AryanSaini26/CodeTrials/tree/main/examples/pair", "");
    save("sketch-review.md", lines.join("\n"));
  };
  render();
  $("replay").hidden = false;
})();
