(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const cells = window.rolloutRuns;
  if (!Array.isArray(cells) || cells.length !== 40) {
    $("error").hidden = false;
    return;
  }
  const params = new URLSearchParams(location.search);
  const pick = (key, keys, fallback) => params.getAll(key).length === 1 &&
    keys.includes(params.get(key)) ? params.get(key) : fallback;
  const names = {
    fresh_old:"Fresh, old format", fresh_new:"Fresh, new format",
    relist_before:"Before call", pending_refresh:"During call", pending_wait:"After reply"
  };
  const formats = {
    stable:["id",{id:41}], optional:["id",{id:41,status:"queued"}],
    required:["id, status",{id:41,status:"queued"}], rename:["job_id",{job_id:41}]
  };
  const rewind = [
    "from more_itertools import seekable", "",
    "items = seekable(range(20), maxlen=5)",
    "list(items)", "items.seek(20)", "items.relative_seek(-2)",
    "assert next(items) == 18", ""
  ].join("\n");
  const patches = {
    base:["Original implementation",18,17],
    1408:["Earlier proposal with the rewind check",19,18],
    1415:["Merged fix without the rewind check",18,18],
    1420:["Revert to the original implementation",18,17]
  };
  const node = (tag, text) => {
    const item = document.createElement(tag);
    item.textContent = text;
    return item;
  };
  function save(name, content, type) {
    const link = document.createElement("a");
    const url = URL.createObjectURL(new Blob([content],{type}));
    link.download = name;
    link.href = url;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }
  const refreshes = ["relist_before","pending_refresh","pending_wait"];
  let timing = pick("when",refreshes,"pending_refresh");
  let patch = pick("patch",Object.keys(patches),"1415");
  $("case").value = pick("case",["tool","preserve"],"tool");
  $("shape").value = pick("shape",Object.keys(formats),"required");
  $("source").textContent = rewind;
  function highlight(id, value) {
    for (const b of $(id).children) b.setAttribute("aria-pressed",String(b.value===value));
  }
  function showRewind() {
    highlight("revision",patch);
    const [note,older,merged] = patches[patch];
    const fails = patch==="1415";
    $("revisionNote").textContent = note;
    $("observed").textContent = fails ? "Expected 18. Got StopIteration." : "Rewind returned 18.";
    $("observed").className = fails ? "bad" : "good";
    $("difference").textContent = fails ? "The merged fix passed all 18 of its own tests. One earlier test still failed."
      : patch==="1408" ? "Both suites passed. The earlier proposal handled the original past-end case and preserved rewinding."
      : "The rewind check passes here. A separate past-end test fails in both newer suites.";
    $("older").textContent = older+" / 19";
    $("merged").textContent = merged+" / 18";
  }
  function showTool() {
    const shape = $("shape").value;
    const group = cells.filter(c => c.shape===shape);
    const selected = group.filter(c => c.scenario===timing);
    const row = selected[0];
    const before = timing === "relist_before", wait = timing==="pending_wait";
    const rejected = row.outcome==="rejected";
    const required = formats[wait?"stable":shape][0];
    const reply = JSON.stringify(formats[row.generation[0]][1]);
    highlight("timing",timing);
    $("steps").replaceChildren();
    row.trace.forEach((event,index) => {
      const item = document.createElement("li");
      const [kind,version] = event.split("=");
      const refresh = kind==="tools/list" && index>0;
      const [title,detail] = {
        "tools/list":[refresh ? "Client refreshes the tool list" : "Client loads the original format",
          "Requires "+formats[version]?.[0]],
        queued:["Server queues the job","One queue entry"],
        "list_changed received":["Client receives a change notice","tools/list_changed"],
        return:["Server returns the reply",reply]
      }[kind];
      const text = document.createElement("div");
      text.append(node("strong",title),node(kind==="return" ? "code" : "span",detail));
      item.append(text);
      if (refresh) item.className = "refresh";
      $("steps").append(item);
    });
    $("outcome").className = rejected ? "bad" : "good";
    $("outcome").textContent = rejected ? "Job queued. Reply rejected." : "Job queued. Reply accepted.";
    $("reason").textContent = rejected
      ? "The client refreshed before the reply arrived. The old reply lacks the newly required "+(shape==="required"?"status":"job_id")+" field."
      : wait ? "The client checked the old reply against the original format, then refreshed its tool list."
      : before ? "The client refreshed first. The job started and finished with the updated format."
      : shape==="stable" ? "The client refreshed mid-call, but both formats require only id."
      : "The client refreshed mid-call. Because status is optional, the original reply still fits.";
    $("reply").textContent = reply;
    $("expects").textContent = required;
    const total = selected.reduce((sum,c) => sum+c.runs,0);
    const accepted = selected.reduce((sum,c) => sum+(c.outcome==="accepted"?c.runs:0),0);
    $("count").textContent = accepted+" of "+total+" replies accepted · "+names[timing].toLowerCase();
    $("baseline").textContent = "Old reply under new rules "+(row.old_accepted_by_new?"passes.":"fails.")+
      " New reply under old rules "+(row.new_accepted_by_old?"passes.":"fails.");
    $("results").replaceChildren();
    for (const [scenario,name] of Object.entries(names)) {
      const tr = document.createElement("tr");
      const th = node("th",name);
      th.scope = "row";
      tr.append(th);
      if (timing===scenario) tr.className = "current";
      for (const sdk of ["1.29.0","1.30.0"]) {
        const cell = group.find(c => c.scenario===scenario && c.sdk===sdk);
        const td = node("td",(cell.outcome==="accepted"?cell.runs:0)+" / "+cell.runs);
        if (cell.outcome!=="accepted") td.className = "bad";
        tr.append(td);
      }
      $("results").append(tr);
    }
    $("save").onclick = () => save("tool-sessions.json", JSON.stringify({
      format:shape, schedule:timing, fixture:"Synthetic queue, one representative trace per repeated result",
      reply:formats[row.generation[0]][1], required:required.split(", "), observations:selected
    },null,2)+"\n","application/json");
  }
  function render() {
    const earlier = $("case").value==="preserve";
    $("tool").hidden=earlier;
    $("preserve").hidden=!earlier;
    $("title").textContent = earlier ? "Which test did the fix leave out?" : "When does a tool update break a call?";
    document.title = (earlier?"Replay an earlier test":"Replay a tool update")+" · CodeTrials";
    $("intro").textContent = earlier ? "Compare four more-itertools revisions using a rewind test from an earlier pull request."
      : "Move the catalog refresh across a running job. These are recorded Python MCP sessions.";
    if (earlier) showRewind();
    else showTool();
    const query = new URLSearchParams(earlier ? {case:"preserve",patch} : {shape:$("shape").value,when:timing});
    if (location.protocol.startsWith("http")) {
      history.replaceState(null,"",location.pathname+"?"+query+location.hash);
    }
  }
  $("case").onchange = $("shape").onchange = render;
  for (const b of $("timing").children) b.onclick = () => { timing = b.value; render(); };
  for (const b of $("revision").children) b.onclick = () => { patch = b.value; render(); };
  $("download").onclick = () => save("check_rewind.py",rewind,"text/plain");
  render();
})();
