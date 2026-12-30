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
  $("case").value = pick("case",["tool","preserve","direction","bridge","cache"],"tool");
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
    },null,2)+"\n","application/json");
  }
  // Never place a file name, tool name, reply, schema or local selection in a URL.
  const planner = window.replyPlanner;
  const schema = key => pairs.versions[key].schema;
  const choices = {
    status:[schema("optional"), schema("required")],
    rename:[schema("stable"), schema("rename")],
    strict:[schema("closed"), {...schema("rename"),additionalProperties:false}],
    closed:[schema("stable"),schema("closed")],
    same:[schema("optional"),schema("optional")]
  };
  $("change").value=pick("change",Object.keys(choices),"status");
  let common = params.get("reply")==="shared" && params.get("case")==="bridge";
  let generation=0, lists=null;

  function clearFiles() {
    generation++;
    lists=null;
    $("old-tools").value=$("new-tools").value="";
    $("catalog-tool").replaceChildren();
    $("choose-tool").hidden=true;
    $("impact").textContent="";
  }
  function noPlan(text) {
    $("plan-body").hidden=true;
    $("plan-error").hidden=false;
    $("plan-error").textContent=text;
    $("save-plan").onclick=null;
    for (const id of ["contract-rows","reply-rows","details-text","plan-headline","plan-reason","plan-tip"]) {
      $(id).replaceChildren();
    }
  }
  async function readFiles() {
    const token=++generation;
    lists=null;
    common=false;
    $("choose-tool").hidden=true;
    $("catalog-tool").replaceChildren();
    $("impact").textContent="";
    const files=[$("old-tools").files[0],$("new-tools").files[0]];
    if (files.some(x=>!x)) return noPlan("Choose both files to compare their output schemas.");
    if (files.some(x=>x.size>1048576)) return noPlan("Choose files up to 1 MiB each.");
    noPlan("Reading both lists locally…");
    try {
      const bytes=await Promise.all(files.map(f=>f.arrayBuffer()));
      if(token!==generation) return;
      const [a,b]=bytes.map(buffer=>planner.parseCatalog(new TextDecoder("utf-8",{fatal:true}).decode(buffer)));
      const matches=[...a.keys()].filter(k=>b.has(k)).sort();
      $("impact").textContent=matches.length+" in both lists · "+(a.size-matches.length)+" removed · "+
        (b.size-matches.length)+" added. Only the selected output is compared.";
      if (!matches.length) return noPlan("No shared tool names. Check both versions.");
      lists=[a,b];
      for (const name of matches) $("catalog-tool").add(new Option(name,name));
      $("choose-tool").hidden=false;
      render();
    } catch {
      if(token===generation) noPlan("Cannot read both lists. Check the file format and limits below.");
    }
  }
  function describe(label,s) {
    const fields=s.required || [];
    const line=node("div","");
    line.append(node("strong",label),node("code",fields.length?fields.join(", "):"No required fields"),
      node("span",s.additionalProperties===false?"Only declared fields":"Extra fields allowed"));
    $("contract-rows").append(line);
  }
  function showPlan() {
    const mode=$("change").value;
    const local=mode==="local";
    $("local-lists").textContent=local?"Clear files":"Open tool lists";
    $("plan-note").textContent=local?"Local files · Output only":"Synthetic MCP contracts · No server needed";
    $("catalog-inputs").hidden=!local;
    if (!planner) return noPlan("The planner could not load. Refresh or run the CLI.");
    if (local && !lists) return noPlan("Choose both files to compare their output schemas.");
    const [a,b]=local?lists.map(m=>m.get($("catalog-tool").value)):choices[mode];
    let result;
    try { result=planner.solve(a,b); }
    catch { return noPlan("Review this tool manually. A schema is missing, empty or outside the supported subset."); }
    const {upgrade,rollback,shared}=result;
    common=common && !!shared && !!(upgrade||rollback);
    $("plan-body").hidden=false;
    $("plan-error").hidden=true;
    $("contract-rows").replaceChildren();
    describe("Required now",a);
    describe("Required after release",b);
    $("details-text").textContent=JSON.stringify({current:a,candidate:b},null,2);
    $("plan-headline").textContent=common?"Both accept this reply"
      :!shared?"No shared reply exists"
      :upgrade&&rollback?"Both directions can fail"
      :upgrade?"Upgrade can fail":rollback?"Rollback can fail":"The contracts agree";
    const reason = {
      status:"The new client requires status. The old server can omit it.",
      rename:"One client requires id and the other requires job_id. Each accepts extra fields.",
      strict:"Each client rejects the other’s ID field. Change the contract or separate the releases.",
      closed:"The old contract allows an extra field. The new one rejects it.",
      same:"Both clients accept the same set of replies."
    };
    $("plan-reason").textContent=common?"Use this shape while both versions are active. Confirm the values still mean the same thing."
      :local?"These examples use the fewest fields needed to show each difference.":reason[mode];
    const first=common?shared:(upgrade||shared), second=common?shared:(rollback||shared);
    const rows=$("reply-rows");
    rows.replaceChildren();
    for (const [title,value,failed] of [["Upgrade",first,upgrade],["Rollback",second,rollback]]) {
      const heading=node("h3",title);
      const fail=!common && !!failed;
      const state=node("span",fail?"Rejected":"Accepted");
      state.className=fail?"bad":"good";
      heading.append(state);
      rows.append(heading,node("code",JSON.stringify(value)));
    }
    $("bridge-toggle").hidden=!shared || !(upgrade||rollback);
    $("bridge-toggle").textContent=common?"Show breaking replies":"Try a shared reply";
    $("plan-tip").textContent=common?"One example works. Other replies can still fail.":!shared?
      "No object satisfies both output schemas.":!upgrade&&!rollback?
      "This only checks the reply structure.":local?
      "A real server might never send this reply.":"A rejection can arrive after the job ran. Check before retrying.";
    const fixture=JSON.stringify({old:{schema:a,reply:first},new:{schema:b,reply:second}})+"\n";
    $("save-plan").disabled=new TextEncoder().encode(fixture).length>65536;
    $("save-plan").onclick=()=>save("replies.json",fixture,"application/json");
    $("fixture-note").textContent=$("save-plan").disabled?"This pair exceeds the 64 KiB replay limit.":
      local?"Includes both local output schemas and the displayed replies. Keep this file private.":
      "Download both schemas and the two replies shown here.";
  }
  setupPairs();
  function render() {
    const earlier = $("case").value==="preserve";
    const directional=$("case").value==="direction";
    const start=$("start").value, end=$("end").value;
    const bridge=$("case").value==="bridge";
    const cache=$("case").value==="cache";
    $("cache").hidden=!cache;
    if (!cache) window.cacheStudy?.clear();
    $("bridge").hidden=!bridge;
    $("tool").hidden=earlier || directional || bridge || cache;
    $("direction").hidden=!directional;
    $("preserve").hidden=!earlier;
    $("title").textContent = earlier ? "Which test did the fix leave out?" : "When does a tool update break a call?";
    document.title = (earlier?"Replay an earlier test":"Replay a tool update")+" · CodeTrials";
    $("intro").textContent = earlier ? "Compare four more-itertools revisions using a rewind test from an earlier pull request."
      : "Move the catalog refresh across a running job. These are recorded Python MCP sessions.";
    if (cache) {
      window.cacheStudy.open(save);
      document.title="Replay a cached session · CodeTrials";
    } else if (bridge) {
      $("title").textContent="Find a reply that breaks a release";
      $("intro").textContent="Compare two output schemas, then try a reply both clients accept.";
      document.title="Plan an MCP reply · CodeTrials";
      showPlan();
    } else if (directional) {
      $("title").textContent="Can you roll back mid-call?";
      $("intro").textContent="Compare two recorded MCP releases in both directions.";
      document.title="Test a rollback · CodeTrials";
      showPair(start,end);
    } else if (earlier) showRewind();
    else showTool();
    const query = new URLSearchParams(directional ? {case:"direction",start,end} : earlier ? {case:"preserve",patch} : {shape:$("shape").value,when:timing});
    if (bridge) {
      query.delete("shape");
      query.delete("when");
      query.set("case","bridge");
      if ($("change").value!=="local") {
        if ($("change").value!=="status") query.set("change",$("change").value);
        if (common) query.set("reply","shared");
      }
    }
    if (cache) {
      query.delete("shape");
      query.delete("when");
      query.set("case","cache");
    }
    if (location.protocol.startsWith("http")) {
      history.replaceState(null,"",location.pathname+"?"+query+location.hash);
    }
  }
  $("bridge-toggle").onclick=()=>{common=!common;render();};
  $("catalog-tool").onchange=()=>{common=false;render();};
  $("change").onchange=()=>{common=false;clearFiles();render();};
  $("local-lists").onclick=()=>{
    const open=$("change").value!=="local";
    $("change").value=open?"local":"status";
    $("change").onchange();
    if (open) $("old-tools").focus();
  };
  $("old-tools").onchange=$("new-tools").onchange=readFiles;
  $("case").onchange = $("shape").onchange = render;
  for (const b of $("timing").children) b.onclick = () => { timing = b.value; render(); };
  for (const b of $("revision").children) b.onclick = () => { patch = b.value; render(); };
  $("download").onclick = () => save("check_rewind.py",rewind,"text/plain");
  render();
})();
