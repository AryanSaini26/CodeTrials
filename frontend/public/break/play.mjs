import { enabled, send, tested } from "./players.mjs";
import { cases, size } from "./cases.mjs";
const $ = (id) => document.getElementById(id);
const money = (n) => "$" + n.toLocaleString("en-US");
const two = (n) => String(n).padStart(2, "0");
const elapsed = (s) => two(Math.floor(s / 60)) + ":" + two(s % 60);
const read = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
};
let scores = read("ct-best-v1", {}),
  index,
  c,
  data,
  start,
  score,
  worker,
  timeout,
  toast;
if (!scores || typeof scores !== "object" || Array.isArray(scores)) scores = {};
for (const { slug, goal } of cases) {
  const best = scores[slug];
  if (
    !best ||
    !Number.isSafeInteger(best.rows) ||
    best.rows < goal ||
    !Number.isSafeInteger(best.seconds) ||
    best.seconds < 0
  )
    delete scores[slug];
}
const sent = new Set(),
  solvedThisVisit = new Set();
function count(name) {
  if (!enabled(window) || sent.has(name)) return;
  sent.add(name);
  send(window, name).catch(() => {});
}
function note(t) {
  $("toast").textContent = t;
  clearTimeout(toast);
  toast = setTimeout(() => ($("toast").textContent = ""), 3000);
}
function modal(title, info) {
  $("heading").textContent = title;
  $("info").innerHTML = info;
  $("modal").showModal();
}
$("help").onclick = () =>
  modal(
    "How to play",
    "<p>1. Read the rule. The SQL looks plausible, but each patch has a bug.</p><p>2. Add a row or change a value. Run the test to compare the patch with the rule. Use as few rows as possible.</p><p>3. Share your score or write a better query. Your clock starts with your first edit or test. There’s no time limit.</p><p>These are original, AI-authored practice examples using fictional data. They aren’t benchmark results for a named model.</p>",
  );
$("counts").onclick = () => {
  modal(
    "Privacy",
    '<p>SQLite runs in your browser. Your rows and queries stay here. Best scores are stored on this device. The site counts daily events. After you edit data and run a test, local flags count this browser once for play, first solve and finishing all three. Clearing site data resets them.</p><p>Only aggregate counts and a broad referral category are saved for analytics. No player ID, fingerprint or full referrer is sent. Do Not Track and Global Privacy Control disable counting.</p><button class="outline" id="choice"></button>',
  );
  try {
    const skipped = localStorage.getItem("skip-counts") === "yes";
    $("choice").textContent = skipped ? "Allow site counts" : "Turn off site counts";
    $("choice").onclick = () => {
      localStorage.setItem("skip-counts", skipped ? "no" : "yes");
      $("modal").close();
      note("Preference updated");
    };
  } catch {
    $("choice").hidden = true;
  }
};
function nav() {
  $("tabs").innerHTML = cases
    .map(
      ({ name, slug }, i) =>
        `<a href="#${slug}" ${index === i ? 'aria-current="page"' : ""} class="${scores[slug] ? "done" : ""}"><span>${scores[slug] ? "✓" : two(i + 1)}</span>${name}</a>`,
    )
    .join("");
  const solved = cases.filter((x) => scores[x.slug]).length;
  $("progress").textContent = solved + " / 3 solved";
  if (solved === 3) {
    const details = document.createElement("button");
    details.textContent = "3 / 3 · Results";
    details.onclick = summary;
    $("progress").replaceChildren(details);
  }
}
function begin() {
  if (!start) {
    start = performance.now();
    count("start");
  }
}
function seconds() {
  return start ? Math.floor((performance.now() - start) / 1000) : 0;
}
setInterval(() => {
  if (start && !score) $("clock").textContent = elapsed(seconds());
}, 500);
function cancel() {
  worker?.terminate();
  worker = null;
  clearTimeout(timeout);
  $("run").disabled = $("verify").disabled = false;
}
function clearResult() {
  cancel();
  score = null;
  $("win").hidden = $("work").hidden = true;
  $("verdict").textContent = "";
  $("repair").setAttribute("aria-expanded", "false");
  $("repair").textContent = "Fix the SQL";
  $("msg").className = "";
  $("bonus").hidden = true;
  const initial = JSON.stringify(data) === JSON.stringify(c.start);
  $("msg").textContent = initial
    ? "Run test to see the starting total, then change one row."
    : size(data) + " rows · Run test to compare the totals.";
}
function draw() {
  clearResult();
  $("tables").replaceChildren();
  for (const [name, cols] of Object.entries(c.tables)) {
    const rows = data[name],
      el = document.createElement("table");
    el.innerHTML = `<caption>${name}<button aria-label="Add row to ${name}" ${rows.length >= 6 ? "disabled" : ""}>${rows.length >= 6 ? "6 row limit" : "+ Add row"}</button></caption><thead><tr>${Object.keys(
      cols,
    )
      .map((k) => '<th scope="col">' + k + "</th>")
      .join("")}<th aria-label="Remove"></th></tr></thead><tbody></tbody>`;
    const add = el.querySelector("button");
    add.onclick = () => {
      begin();
      rows.push([rows.at(-1)[0] + 1, ...rows.at(-1).slice(1)]);
      if (name === "payments") rows.at(-1)[2] = "paid";
      draw();
      $(name + "-" + rows.at(-1)[0] + "-1").focus();
    };
    for (const [pos, row] of rows.entries()) {
      const tr = el.tBodies[0].insertRow();
      Object.entries(cols).forEach(([key, type], i) => {
        const cell = tr.insertCell();
        if (type === null) {
          cell.textContent = row[i];
          return;
        }
        const values = Array.isArray(type)
          ? type
          : [...data.orders.map((r) => r[0]), ...(type.endsWith("?") ? [null] : [])];
        const select = document.createElement("select");
        select.id = name + "-" + row[0] + "-" + i;
        select.name = select.id;
        select.setAttribute("aria-label", name + " " + row[0] + " " + key);
        for (const value of values)
          select.add(
            new Option(
              value === null ? "NULL" : key === "amount" ? money(value) : String(value),
              String(value),
              false,
              value === row[i],
            ),
          );
        select.onchange = () => {
          begin();
          row[i] = values[select.selectedIndex];
          clearResult();
        };
        cell.append(select);
      });
      const del = document.createElement("button");
      del.disabled = rows.length === 1;
      del.textContent = "×";
      del.setAttribute("aria-label", "Remove " + name + " " + row[0]);
      del.onclick = () => {
        begin();
        rows.splice(pos, 1);
        if (name === "orders")
          for (const r of data.payments || data.refunds) if (r[1] === row[0]) r[1] = rows[0][0];
        draw();
        $(name + "-" + rows[0][0] + "-1").focus();
      };
      tr.insertCell().append(del);
    }
    $("tables").append(el);
  }
}
function load() {
  index = Math.max(
    0,
    cases.findIndex((x) => "#" + x.slug === location.hash),
  );
  c = cases[index];
  data = structuredClone(c.start);
  start = 0;
  nav();
  $("title").textContent = c.name;
  $("num").textContent = "CHALLENGE 0" + (index + 1) + " / 03";
  $("clock").textContent = "00:00";
  $("brief").textContent = c.brief;
  $("target").textContent = "Target: " + c.goal + " rows";
  $("sql").innerHTML = c.sql
    .split("\n")
    .map(
      (line, i) =>
        `<span data-line="${i + 1}"><code>${line.replace(/\b(SELECT|FROM|JOIN|AS|ON|WHERE|DISTINCT|NOT|IN)\b/g, "<b>$1</b>").replace(/SUM|COALESCE|'paid'/g, "<strong>$&</strong>")}</code></span>`,
    )
    .join("");
  $("tip").hidden = true;
  $("tip").textContent = c.hint;
  $("hint").setAttribute("aria-expanded", "false");
  $("hint").textContent = "Show hint";
  $("edit").value = c.sql;
  draw();
}
$("hint").onclick = () => {
  const open = $("tip").hidden;
  $("tip").hidden = !open;
  $("hint").textContent = open ? "Hide hint" : "Show hint";
  $("hint").setAttribute("aria-expanded", open);
};
$("reset").onclick = load;
window.onhashchange = () => {
  load();
  $("tabs").scrollIntoView({ block: "start" });
};
function run(fix) {
  cancel();
  begin();
  const status = fix ? $("verdict") : $("msg");
  status.textContent = fix ? "Checking your fix…" : "Running SQLite…";
  $("run").disabled = $("verify").disabled = true;
  const fail = (msg) => {
    cancel();
    status.textContent = msg;
  };
  worker = new Worker("runner.js");
  worker.onerror = () => fail("SQLite could not start. Reload the page and retry.");
  timeout = setTimeout(() => fail("Time limit reached. Try a simpler query or reload."), 8000);
  worker.onmessage = ({ data: r }) => {
    cancel();
    if (r.error) {
      status.textContent = r.error;
      return;
    }
    if (fix) {
      if (r.failure) {
        const f = r.failure;
        status.textContent =
          "Case " +
          (f.i + 1) +
          " failed. Expected " +
          money(f.expected) +
          ", received " +
          money(f.actual) +
          ".\n" +
          JSON.stringify(f.rows);
      } else {
        score.fixed = true;
        status.textContent = "✓ All " + r.passed + " datasets passed, including yours.";
        count("fix");
      }
      return;
    }
    tested(
      window,
      data,
      c.start,
      r.actual !== r.expected,
      cases.every((x) => x === c || scores[x.slug]),
    );
    if (r.actual === r.expected) {
      status.textContent =
        "Both returned " + money(r.actual) + ". " +
        (index === 0 && data.payments.length === 1
          ? "Add a row to payments, then run again."
          : "Change a value or try the hint.");
      return;
    }
    if (!score) score = { rows: size(data), seconds: seconds(), fixed: false };
    $("clock").textContent = elapsed(score.seconds);
    const best = scores[c.slug];
    if (!best || score.rows < best.rows || (score.rows === best.rows && score.seconds < best.seconds))
      scores[c.slug] = { rows: score.rows, seconds: score.seconds };
    try {
      localStorage.setItem("ct-best-v1", JSON.stringify(scores));
    } catch {
      /* Play without persistence. */
    }
    count(c.slug);
    solvedThisVisit.add(c.slug);
    if (solvedThisVisit.size === cases.length) count("complete");
    nav();
    status.className = "success";
    status.textContent = "✓ Patch broken in " + score.rows + " rows · " + elapsed(score.seconds);
    $("grade").textContent = score.rows === c.goal ? "✓ MINIMUM ROWS" : "✓ PATCH BROKEN";
    $("result").textContent = "Patch " + money(r.actual) + " · Expected " + money(r.expected);
    $("why").textContent = c.why;
    if (r.bonus) {
      const { totals, broken, distinct } = r.bonus;
      $("bonus").hidden = false;
      $("bonus-score").textContent = broken + " of 3 queries broken" +
        (distinct ? " · Four distinct totals" : "");
      $("totals").replaceChildren();
      const labels = ["First delivery (correct)", "Distinct pairs", "Distinct amounts", "Max per event"];
      [r.expected, ...totals].forEach((total, i) => {
        const label = document.createElement("dt");
        label.textContent = labels[i];
        const value = document.createElement("dd");
        value.textContent = money(total);
        $("totals").append(label, value);
      });
      $("bonus-tip").textContent = distinct
        ? score.rows === 4 ? "Perfect! Four rows is the minimum for four different totals."
          : "All totals differ. Can you do it in four rows?"
        : "Can you make all three queries wrong with a different total each? Aim for four rows.";
    }
    const next = cases.find((x) => !scores[x.slug]);
    $("next").textContent = next ? "Play " + next.name + " →" : "View results";
    $("next").onclick = () => (next ? (location.hash = next.slug) : summary());
    $("win").hidden = false;
    $("win").focus({ preventScroll: true });
    $("win").scrollIntoView({ block: "nearest" });
  };
  worker.postMessage([index, data, fix ? $("edit").value : undefined]);
}
$("run").onclick = () => run(false);
$("repair").onclick = () => {
  const open = $("work").hidden;
  $("work").hidden = !open;
  $("repair").textContent = open ? "Hide editor" : "Fix the SQL";
  $("repair").setAttribute("aria-expanded", open);
  if (open) $("edit").focus();
};
$("edit").oninput = () => {
  cancel();
  $("verdict").textContent = "";
};
$("verify").onclick = () => run(true);
$("reveal").onclick = () => {
  cancel();
  $("edit").value = c.fixed;
  $("verdict").textContent = "Reference solution loaded. Run it to check the results.";
};
function summary() {
  modal(
    "All three solved",
    cases
      .map(
        (x) =>
          `<p><b>${x.name}</b> · ${scores[x.slug].rows} rows · ${elapsed(scores[x.slug].seconds)}</p>`,
      )
      .join("") +
      '<button class="primary" id="all">Share all three</button><button id="more">I’d play more challenges</button>',
  );
  $("all").onclick = () => {
    $("modal").close();
    share("all");
  };
  $("more").onclick = () => {
    count("more");
    $("more").textContent = "Thanks for the feedback!";
    $("more").disabled = true;
  };
}
async function share(kind) {
  const all = kind === "all",
    invitation = kind === "invite";
  const message = all
    ? "I broke all 3 SQL patches in " + cases.reduce((n, x) => n + scores[x.slug].rows, 0) + " rows."
    : invitation
      ? "Can you break " + c.name + " in " + c.goal + " rows?"
      : "I broke " +
        c.name +
        " in " +
        score.rows +
        " rows · " +
        elapsed(score.seconds) +
        (score.fixed ? " · Fix passed 101 checks!" : "");
  const text = "CodeTrials — " + message + (invitation ? "" : " Can you beat it?");
  const url = location.origin + location.pathname + (all ? "" : "#" + c.slug);
  try {
    if (navigator.share) await navigator.share({ title: "Break the AI Patch", text, url });
    else {
      await navigator.clipboard.writeText(text + "\n" + url);
      note("Challenge copied to clipboard");
    }
    count("share");
  } catch (e) {
    if (e.name === "AbortError") return;
    modal(
      "Copy to share",
      '<textarea name="message" readonly aria-label="Share text" id="copy"></textarea>',
    );
    $("copy").value = text + "\n" + url;
    $("copy").select();
  }
}
$("invite").onclick = () => share("invite");
$("share").onclick = () => share("score");
$("card").onclick = () => {
  const canvas = document.createElement("canvas");
  canvas.width = 1200;
  canvas.height = 630;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#171930";
  ctx.fillRect(0, 0, 1200, 630);
  ctx.fillStyle = "#a9aaff";
  ctx.font = "bold 32px monospace";
  ctx.fillText("CODETRIALS   /   0" + (index + 1) + "   /   PATCH BROKEN", 66, 98);
  ctx.fillStyle = "white";
  ctx.font = "bold 84px sans-serif";
  ctx.fillText(c.name, 66, 236);
  ctx.drawImage(document.querySelector(".hero img"), 760, 122, 385, 170);
  ctx.fillStyle = "#89ecd3";
  ctx.font = "bold 54px monospace";
  ctx.fillText(
    score.rows + " rows  ·  " + elapsed(score.seconds) + (score.fixed ? "  ·  101 checks passed" : ""),
    66,
    370,
  );
  ctx.fillStyle = "white";
  ctx.font = "36px sans-serif";
  ctx.fillText("Can you beat it?    aryansaini.dev/break/#" + c.slug, 66, 540);
  const a = document.createElement("a");
  a.download = "CodeTrials-" + c.slug + ".png";
  a.href = canvas.toDataURL();
  a.click();
  count("card");
};
load();
count("open");
