/* Inspect only the shape and presence of a captured output. Never display private
   filenames, tool names, schema properties, text or values from local files. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const labels = {current:"Current", bridge:"Bridge", rollback:"Rollback"};
  const sdk = {current:"1.10.0", bridge:"Bridge", rollback:"1.9.4"};
  const check = ok => { if (!ok) throw Error("Unsupported capture"); };
  const record = v => v !== null && typeof v==="object" && !Array.isArray(v);
  const planner = window.replyPlanner;
  let epoch = 0;
  function inspect(data) {
    check(record(data));
    const stages = Object.hasOwn(data,"bridge") ? ["current","bridge","rollback"] : ["current","rollback"];
    check(Object.keys(data).length===stages.length);
    for (const key of stages) {
      const capture = data[key];
      check(record(capture) && Object.keys(capture).length===2);
      const {tool, reply} = capture;
      check(record(tool) && typeof tool.name==="string" && tool.name &&
        tool.name===data.current.tool.name && tool.inputSchema?.type==="object");
      check(record(reply) && [undefined,false].includes(reply.isError) && Array.isArray(reply.content));
      check(reply.content.every(block=>block?.type==="text" && typeof block.text==="string"));
      check(!Object.hasOwn(reply,"structuredContent") || record(reply.structuredContent));
    }
    const rows = stages.flatMap(start=>stages.map(end=>{
      const payload = data[end].reply.structuredContent;
      const schema = data[start].tool.outputSchema;
      const next = data[end].tool.outputSchema;
      return {
        start,end,
        before:planner.evaluate(schema,payload), after:planner.evaluate(next,payload),
        schema:schema!==undefined, next:next!==undefined, payload:payload!==undefined
      };
    }));
    return {stages,rows};
  }
  const matrix = $("cache-matrix");
  const refresh = $("cache-refresh");
  function clear() {
    epoch++;
    $("cache-file").value="";
    $("cache-study").hidden=true;
    $("cache-error").hidden=true;
    $("cache-reset").hidden=true;
    matrix.replaceChildren();
    refresh.onclick=null;
  }
  function draw(data,local) {
    const {stages,rows} = inspect(data);
    const names = local ? labels : sdk;
    const rejected = rows.filter(r=>r.before!=="accepted");
    const fresh = rejected.filter(r=>r.start===r.end).length;
    $("title").textContent=local?"Check your saved tool lists":"Same answer. Why did the rollback fail?";
    $("intro").textContent=local?"Local captures · Comparing output shapes only. No calls sent.":
      "FastMCP returns 16 on both versions. An open session can still reject the reply.";
    $("cache-count").textContent=fresh ? fresh+" fresh "+(fresh===1?"check":"checks")+" failed. Fix those replies first." :
      rejected.length ? "All fresh checks pass. Saved lists reject "+rejected.length+" of "+rows.length+" replies." :
      "All "+rows.length+" combinations accept these samples.";
    // A client keeps its last catalog until it explicitly requests another.
    const plan = (route) => {
      const accepts = (a,b) => rows.some(r=>r.start===a && r.end===b && r.before==="accepted");
      const broken = route.filter(key=>!accepts(key,key));
      if (broken.length) return "Fix fresh replies on "+broken.map(k=>names[k]).join(", ")+" first.";
      const stops = route.slice(1);
      const options = [[], ...stops.map(k=>[k]), stops];
      for (const choice of options) {
        let saved=route[0];
        if (stops.every(k=>{
          if (choice.includes(k)) saved=k;
          return accepts(saved,k);
        })) return choice.length ?
          "Refresh before the first call on "+choice.map(k=>names[k]).join(" and ")+"." :
          "Keep the original list throughout.";
      }
      throw Error("No valid schedule");
    };
    let advice = $("cache-plan");
    if (!advice) {
      advice = document.createElement("div");
      advice.id = "cache-plan";
      $("cache-count").after(advice);
    }
    advice.replaceChildren();
    const title=document.createElement("h3");
    title.textContent="Fewest refreshes for one open session";
    advice.append(title);
    for (const [label,route] of [["Rollback",stages],["Recovery",[...stages].reverse()]]) {
      const line=document.createElement("p");
      const heading=document.createElement("strong");
      heading.textContent=label+" · ";
      line.append(heading,plan(route));
      advice.append(line);
    }
    const scope=document.createElement("small");
    scope.textContent="Assumes a fresh start and a call at each stage. Covers these samples only.";
    advice.append(scope);
    const buttons = new Map();
    function select(row, refreshed) {
      const status = refreshed ? row.after : row.before;
      const ok = status==="accepted";
      const schema = refreshed ? row.next : row.schema;
      for (const [other,button] of buttons) button.setAttribute("aria-pressed", String(other===row));
      $("cache-pair").textContent=(refreshed?"Refreshed":"Saved")+" list from "+names[refreshed?row.end:row.start]+" · Reply from "+names[row.end];
      $("cache-result").textContent=ok?"Reply accepted":"Reply rejected";
      $("cache-result").className=ok?"good":"bad";
      $("cache-why").textContent=ok ? schema ?
        "The structured reply matches the output schema." :
        "This list has no output schema. The client skips structured output validation." :
        (status==="missing_structured"?"The client expects structured data. This reply has none.":"The structured data violates the output schema.")+
        (row.after!=="accepted"?" A fresh session fails too. Fix the server reply before retrying.":
          " Refresh the list before the next call.");
      $("cache-schema").textContent=schema?(local?"Present":"Requires result"):"Absent";
      $("cache-reply").textContent=row.payload?(local?"Present":JSON.stringify(data[row.end].reply.structuredContent)):"Absent";
      refresh.textContent=refreshed?"Restore saved list":"Refresh tool list";
      refresh.onclick=()=>select(row,!refreshed);
    }
    matrix.replaceChildren();
    const header = matrix.createTHead().insertRow();
    function heading(tr, scope, text) {
      const th=document.createElement("th");
      th.scope=scope;
      th.textContent=text;
      tr.append(th);
    }
    heading(header,"col","Saved list");
    for (const end of stages) heading(header,"col",names[end]);
    const body = matrix.createTBody();
    for (const start of stages) {
      const tr = body.insertRow();
      heading(tr,"row",names[start]);
      for (const row of rows.filter(r=>r.start===start)) {
        const button = document.createElement("button");
        const pass = row.before==="accepted";
        button.className=pass?"keep":"wrong";
        button.dataset.reply=names[row.end];
        button.textContent=pass?"Pass":"Fail";
        button.setAttribute("aria-label",names[start]+" list, "+names[row.end]+" reply, "+button.textContent);
        button.onclick=()=>select(row,false);
        buttons.set(row,button);
        tr.insertCell().append(button);
      }
    }
    select(rejected[0] || rows[stages.length-1],false);
    $("cache-error").hidden=true;
    $("cache-study").hidden=false;
    $("cache-reset").hidden=!local;
    $("cache-save").hidden=local;
  }
  function example() {
    clear();
    draw(window.sessionCapture,false);
  }
  $("cache-reset").onclick=()=>{
    example();
    $("cache-open").focus();
  };
  $("cache-open").onclick=()=>$("cache-file").click();
  $("cache-file").onchange=async event=>{
    const file=event.target.files[0];
    if (!file) return;
    clear();
    const request=epoch;
    $("cache-reset").hidden=false;
    $("cache-save").hidden=true;
    $("cache-error").hidden=false;
    $("cache-error").textContent="Reading capture…";
    $("title").textContent="Check your saved tool lists";
    $("intro").textContent="Local file · Nothing is sent to a server.";
    try {
      check(file.size<=65536);
      const bytes=await file.arrayBuffer();
      if (request!==epoch) return;
      draw(planner.parseDocument(new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes)),true);
    } catch {
      if (request===epoch) $("cache-error").textContent="Cannot compare this file. Use the same tool in current and rollback, text replies and flat output schemas. See the capture guide below.";
    }
  };
  window.cacheStudy = {
    clear,
    open(save) {
      $("cache-save").onclick=()=>save("cache.json",JSON.stringify(window.sessionCapture,null,2)+"\n","application/json");
      example();
    }
  };
})();
