(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const cells = window.rolloutRuns;
  const pairs = window.releasePairs;
  if (!Array.isArray(cells) || cells.length !== 40 || !pairs?.versions || !pairs?.accepted) {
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
  $("case").value = pick("case",["tool","preserve","direction"],"tool");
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
    const lanes = [$("server-lane"), $("client-lane")];
    for (const lane of lanes) {
      lane.replaceChildren(lane.firstElementChild);
      lane.style.setProperty("--events", String(row.trace.length));
    }
    $("order-summary").textContent = before ? "The refresh comes before the job enters the queue."
      : wait ? "The server sends its reply before the client refreshes."
      : "The refresh lands between queueing the job and returning its reply.";
    row.trace.forEach((event,index) => {
      const item = document.createElement("li");
      const [kind,version] = event.split("=");
      const refresh = kind==="tools/list" && index>0;
      const server = kind==="queued" || kind==="return";
      const action = {"tools/list":refresh?"Refresh":"Load",queued:"Queue",return:"Send",
        "list_changed received":"Notice"}[kind];
      lanes.forEach((lane,i) => {
        const active = server===(i===0);
        const eventCell = node("span",active?action:"");
        if (active) {
          eventCell.prepend(node("b",String(index+1)));
          if (refresh) eventCell.className="moved";
        }
        lane.append(eventCell);
      });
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
    const client = node("span", rejected ? "Reply rejected." : "Reply accepted.");
    client.className = rejected ? "bad" : "good";
    $("outcome").replaceChildren(node("span","Job queued."), " ", client);
    $("reason").textContent = rejected
      ? "The client refreshed first. The reply lacks the required "+(shape==="required"?"status":"job_id")+" field."
      : wait ? "The client checked the original reply before refreshing."
      : before ? "The client refreshed first. The job started and finished with the updated format."
      : shape==="stable" ? "The client refreshed mid-call, but both formats require only id."
      : "The client refreshed mid-call. Because status is optional, the original reply still fits.";
    $("reply").textContent = reply;
    $("expects").textContent = required;
    const total = selected.reduce((sum,c) => sum+c.runs,0);
    const accepted = selected.reduce((sum,c) => sum+(c.outcome==="accepted"?c.runs:0),0);
    $("count").textContent = accepted+" of "+total+" replies accepted · "+names[timing].toLowerCase();
    const all = cells.filter(c => c.scenario === timing);
    const lost = all.reduce((sum,c) => sum + (c.outcome==="rejected" ? c.runs : 0),0);
    $("overall").textContent = "Across all four formats, "+lost+" of 40 replies were rejected.";
    $("open-direction").href = "?case=direction&start=stable&end="+(shape==="stable" ? "required" : shape);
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
  const labels = {
    stable:"ID only", closed:"Strict ID", optional:"Optional, sent", omitted:"Optional, omitted",
    required:"Required status", enum:"Status must be done", rename:"Rename ID"
  };
  const short = ["ID","Strict","Sent","Omit","Req","Done","New"];
  const versions = Object.keys(labels);
  const rules = {
    stable:"id", closed:"only id, no other fields", optional:"id, status optional",
    omitted:"id, status optional", required:"id and status", enum:"id and status = done", rename:"job_id"
  };
  const map = [];
  function setupPairs() {
    for (const key of ["start","end"]) {
      for (const v of versions) $(key).add(new Option(labels[v],v));
      $(key).value = pick(key,versions,key==="start"?"omitted":"required");
      $(key).onchange = () => {
        const other = $(key==="start"?"end":"start");
        if (other.value===$(key).value) other.value=$(key).dataset.previous;
        render();
      };
    }
    $("swap").onclick = () => {
      const start=$("start").value;
      $("start").value=$("end").value;
      $("end").value=start;
      render();
    };
    if ($("start").value===$("end").value) $("end").value=versions.find(v=>v!==$("start").value);
    const table = $("pairs");
    const head=table.createTHead().insertRow();
    head.append(node("th",""));
    short.forEach(name=>head.append(node("th",name)));
    const body=table.createTBody();
    versions.forEach((from,i) => {
      const row=body.insertRow();
      const title=node("th",short[i]);
      title.scope="row";
      row.append(title);
      for (const to of versions) {
        const cell=row.insertCell();
        if(from===to){ cell.textContent="–";continue; }
        const ok=pairs.accepted[from][to];
        const b=node("button",ok?"✓":"×");
        b.className=ok?"keep":"wrong";
        b.setAttribute("aria-label",labels[from]+" to "+labels[to]+(ok?", accepted":", rejected"));
        b.title=b.getAttribute("aria-label");
        b.onclick=()=>{
          $("start").value=from;
          $("end").value=to;
          render();
          if (matchMedia("(max-width:810px)").matches) {
            $("direction-outcome").focus();
          }
        };
        cell.append(b);
        map.push({from,to,b});
      }
    });
    $("direction-outcome").tabIndex=-1;
  }
  function showPair(start,end) {
    $("start").dataset.previous=start;
    $("end").dataset.previous=end;
    const upgrade=pairs.accepted[start][end];
    const rollback=pairs.accepted[end][start];
    $("direction-outcome").textContent=upgrade===rollback
      ? (upgrade?"Both replies accepted.":"Both replies rejected.")
      : (upgrade?"Only rollback fails.":"Only upgrade fails.");
    $("pair-detail").textContent="The server queued the job once in each direction. The client checked the pending reply against the refreshed format.";
    $("compare-pair").replaceChildren();
    for (const [from,to,title] of [[start,end,"Upgrade"],[end,start,"Rollback"]]) {
      const passed=pairs.accepted[from][to];
      const h=node("h3",title);
      const verdict=node("span", passed ? "Accepted" : "Rejected");
      verdict.className=passed?"good":"bad";
      h.append(verdict);
      $("compare-pair").append(h,node("code",JSON.stringify(pairs.versions[from].reply)),
        node("p","Client expects "+rules[to]+"."));
    }
    for (const {from,to,b} of map) {
      b.setAttribute("aria-pressed",String(from===start && to===end));
      b.classList.toggle("reverse",from===end && to===start);
    }
    $("save-fixture").onclick=()=>save("release.json", JSON.stringify({
      old:pairs.versions[start], new:pairs.versions[end]
    },null,2)+"\\n","application/json");
  }
  setupPairs();
  function render() {
    const earlier = $("case").value==="preserve";
    const directional=$("case").value==="direction";
    const start=$("start").value, end=$("end").value;
    $("tool").hidden=earlier || directional;
    $("direction").hidden=!directional;
    $("preserve").hidden=!earlier;
    $("title").textContent = earlier ? "Which test did the fix leave out?" : "When does a tool update break a call?";
    document.title = (earlier?"Replay an earlier test":"Replay a tool update")+" · CodeTrials";
    $("intro").textContent = earlier ? "Compare four more-itertools revisions using a rewind test from an earlier pull request."
      : "Move the catalog refresh across a running job. These are recorded Python MCP sessions.";
    if (directional) {
      $("title").textContent="Can you roll back mid-call?";
      $("intro").textContent="Compare two recorded MCP releases in both directions.";
      document.title="Test a rollback · CodeTrials";
      showPair(start,end);
    } else if (earlier) showRewind();
    else showTool();
    const query = new URLSearchParams(directional ? {case:"direction",start,end} : earlier ? {case:"preserve",patch} : {shape:$("shape").value,when:timing});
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
