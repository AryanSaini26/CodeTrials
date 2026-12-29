/* CodeTrials local review. No report content is interpreted as code or HTML. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const own = (obj, key) => Object.hasOwn(obj, key);
  const statuses = {behavior_gap:"Behavior gap", test_gap:"Test gap", exception:"Exception", verified:"Matches", unverified:"Unverified"};
  const VERSION = "codetrials.rules.v1";
  const LIMIT = 65536;
  const bytes = (s) => new TextEncoder().encode(s).length;
  const same = (x,y) => JSON.stringify(x) === JSON.stringify(y);
  const usable = (s) => ["behavior_gap", "test_gap", "verified"].includes(s);
  const record = (v) => !!v && typeof v === "object" && !Array.isArray(v);
  const label = (v) => typeof v === "string" && /^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$/.test(v);
  const note = (v) => typeof v === "string" && /^[ -~]{1,240}$/.test(v) && v.trim()===v;
  function check(ok, msg="Check the rule report format.") {
    if (!ok) throw new Error(msg);
  }
  function keys(obj, required) {
    check(record(obj) && required.length === Object.keys(obj).length && required.every(k => own(obj,k)), "Missing or unexpected fields. Check the example JSON.");
  }
  function fields(obj) {
    check(record(obj) && Object.keys(obj).length > 0 && Object.keys(obj).length <= 12, "Use 1 to 12 named fields per object.");
    for (const [k,v] of Object.entries(obj)) {
      check(label(k) && (Number.isSafeInteger(v) || typeof v === "boolean" || note(v) || (Array.isArray(v) && v.length <= 32 && v.every(Number.isSafeInteger))), "Use short field names and safe integers, booleans, ASCII strings or integer lists.");
    }
  }
  function parseReport(raw) {
    check(bytes(raw) <= LIMIT,"Keep the JSON file under 64 KiB.");
    // Reject duplicate names and non-integer number tokens before JSON.parse normalizes them.
    const stack = [];
    const tokens = /"(?:[^"\\]|\\.)*"|[{}[\]]|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    let token;
    while ((token = tokens.exec(raw))) {
      const value = token[0];
      if (value === "{" || value === "[") {
        check(stack.length < 12,"The report is nested too deeply.");
        stack.push(new Set());
      } else if (value === "}" || value === "]") stack.pop();
      else if (value[0] === '"') {
        if (/^\s*:/.test(raw.slice(tokens.lastIndex))) {
          const key = JSON.parse(value), names = stack.at(-1);
          check(names && !names.has(key), "Each JSON field must appear only once.");
          names.add(key);
        }
      } else check(/^-?\d+$/.test(value) && Number.isSafeInteger(Number(value)), "Use safe whole numbers.");
    }
    const doc = JSON.parse(raw);
    keys(doc, ["version","rule","observed"]);
    check(doc.version === VERSION,"Expected a CodeTrials rules v1 report.");
    const {rule:r,observed:o} = doc;
    keys(r,["name","source","target","expectation","reviewer","probes"]);
    check([r.name,r.source,r.target].every(label) && r.source !== r.target,"Give the two operations distinct identifiers.");
    check(note(r.expectation) && (r.reviewer === null || label(r.reviewer)), "Use a short ASCII expectation and a reviewer alias or null.");
    check(Array.isArray(r.probes) && r.probes.length >= 1 && r.probes.length <= 32,"Include 1 to 32 inputs.");
    const ids = new Set(), signatures = new Set();
    for (const probe of r.probes) {
      keys(probe,["id","input","expected","exception"]);
      check(label(probe.id) && !ids.has(probe.id),"Give each input a unique short identifier.");
      fields(probe.input); fields(probe.expected);
      check(probe.exception === null || note(probe.exception),"Give each exception a short explanation.");
      const signature = JSON.stringify(probe.input,Object.keys(probe.input).sort());
      check(!signatures.has(signature),"Duplicate input. Change its values or remove it.");
      ids.add(probe.id); signatures.add(signature);
    }
    keys(o,["source","target","tested"]);
    for (const [key,rows] of Object.entries(o)) {
      check(record(rows));
      for (const [id,obj] of Object.entries(rows)) {
        check(ids.has(id),"Unknown input ID in the observations.");
        if (key === "tested") check(typeof obj === "boolean","Use true or false for test coverage.");
        else fields(obj);
      }
    }
    return doc;
  }
  function read(rows,id) { return own(rows,id) ? rows[id] : undefined; }
  function inspect(doc,probe) {
    const {id,expected,exception} = probe;
    const {source,target,tested} = doc.observed;
    const from = read(source,id) ?? {}, to = read(target,id) ?? {};
    const names = Object.keys(expected);
    const different = names.filter(k => own(to,k) && !same(expected[k],to[k])).sort();
    const missing = names.filter(k => !own(to,k));
    const row = (state, reason) => ({id,state,reason,different,missing,probe,from,to});
    if (doc.rule.reviewer === null) return row("unverified","This rule is a draft. A reviewer needs to check its expectations.");
    if (exception) return row("exception",exception);
    if (!names.every(k => own(from,k) && same(expected[k],from[k]))) return row("unverified","The source did not establish every expectation. Check its observations first.");
    if (different.length) return row("behavior_gap","Different fields on the target include " + different.join(", ") + ".");
    if (missing.length) return row("unverified","The target has no observation for " + missing.join(", ") + ".");
    if (read(tested,id) === undefined) return row("unverified","Values match. Whether a regression test covers this input is unknown.");
    if (!tested[id]) return row("test_gap","The target matches, but this input has no reported test. Save it as a regression.");
    return row("verified","The source and target match every expected field. The report marks this input as tested.");
  }
  function newReport(name,source,target,expectation) {
    return {version:VERSION, rule:{name,source,target,expectation,reviewer:"demo",probes:[]},observed:{source:{},target:{},tested:{}}};
  }
  function add(doc,id,input,expected,target,tested=true,exception=null) {
    doc.rule.probes.push({id,input,expected,exception});
    doc.observed.source[id] = expected;
    if (target) doc.observed.target[id] = target;
    if (tested !== null) doc.observed.tested[id] = tested;
  }
  const sourceURL = "https://github.com/";
  const examples = {
    timer: {
      url:"Netflix/spectator/pull/1307#discussion_r4483409178",
      variants:["First attempt","Revised"],
      build(revised) {
        const doc = newReport("accepted-events","Summary.record","Timer.record","Count zero once and omit negative values from both the total and histogram.");
        for (const [id,values,registry] of [["mixed",[-5,0,500,-1],"all"],["default",[-5,0,500,-1],"filtered"],["zero",[0],"all"],["positive",[20,30],"all"],["negative",[-2],"all"]]) {
          const buckets = values.filter(n => n >= 0).length;
          add(doc,id,{values,registry},{count:buckets,buckets},{count:revised || registry === "filtered" ? buckets : values.length,buckets});
        }
        return doc;
      }
    },
    limit: {
      url:"DataDog/dd-trace-go/pull/6240#discussion_r5035018169",
      variants:["Initial tests","More tests"],
      build(revised) {
        const doc = newReport("line-limit","SplitTrace.write","TraceWriter.write","Respect the line limit including the final bracket. Preserve separate cases for exact fit and overflow.");
        for (const path of ["single","retry","split"]) for (const offset of [1,0]) {
          const values = {withinLimit:true,dropped:path==="single" && offset===1};
          add(doc,path+(offset ? "-over":"-fit"),{path,extraBytes:offset},values,values,revised || path==="split");
        }
        return doc;
      }
    },
    time: {
      url:"duckdb/duckdb-go/pull/276#issuecomment-7928518263",
      variants:["First guard","Revised"],
      build(revised) {
        const doc = newReport("finite-time","Database.accepts","Driver.bind","Accept the finite lower endpoint. Reject the adjacent negative infinity sentinel.");
        for (const path of ["parameter","typed","appender","udf"]) {
          add(doc,path,{path,nanoseconds:"-9223372036854775808"},{finite:true},{finite:revised});
        }
        add(doc,"sentinel",{path:"parameter",nanoseconds:"-9223372036854775807"},{finite:false},{finite:false});
        return doc;
      }
    },
    lease: {
      url:"reddit/achilles-sdk/pull/155#discussion_r5035102682",
      variants:[],
      build() {
        const doc = newReport("handoff","Object.delete","Lease.pending","Clear stale ownership gauges after a handoff. Preserve cumulative counts on temporary ownership loss.");
        add(doc,"events",{kind:"cumulative"},{cleared:true},{cleared:false},null,"A temporary handoff preserves the cumulative count in case the owner returns.");
        add(doc,"gauges",{kind:"gauge"},{cleared:true},{cleared:true});
        add(doc,"timing",{kind:"elapsed"},{cleared:true},{cleared:false},null,"Retain timing state while the object can be reacquired.");
        return doc;
      }
    },
    chat: {
      url:"cloudflare/agents/issues/2464#issuecomment-7114851826",
      variants:["Stale write","Repaired"],
      build(revised) {
        const doc = newReport("chat-delivery","Chat.connected","Chat.resume","Keep one job, one visible result and one stored result after a duplicate callback.");
        for (const client of ["old","new","stale"]) for (const timing of ["early","late"]) for (const id of ["same","missing"]) {
          const values = {jobs:1,visible:1,stored:1,next:1};
          const received = {...values};
          if (!revised && timing==="late" && client!=="new") {
            if (id==="same") received.visible = received.stored = 0;
            else received.next = 2;
          }
          add(doc,[client,timing,id].join("-"),{client,timing,id},values,received);
        }
        return doc;
      }
    }
  };


  let localReport, current, selected, revised = false, rows;
  const key = () => $("example").value;
  const labels = {mixed:"Accept all",default:"Filtered registry",zero:"Zero only",positive:"Positive only",negative:"Negative only"};
  const inputName = (id) => key()==="timer" && own(labels,id) ? labels[id] : id;
  function element(tag,text,klass) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (klass) node.className = klass;
    return node;
  }
  function matrix(row) {
    const grid = element("div",undefined,"matrix");
    const {values,registry} = row.probe.input;
    grid.style.setProperty("--cols",String(values.length));
    const inspect = (n,index) => {
      const counted = n>=0 || (!revised && registry==="all");
      for (const cell of grid.children) cell.classList.remove("inspected");
      const target = grid.querySelectorAll("button")[index];
      target.classList.add("inspected");
      target.focus({preventScroll:true});
      $("event").hidden=false;
      $("event").textContent = "Event " + (index+1) + " · " + n + ". " + (n>=0
        ? "The timer and histogram both count this value."
        : counted ? "The timer adds one to the total. The histogram skips this negative value."
        : revised ? "The revised timer skips this negative value before it reaches either counter."
        : "The registry drops this negative value before counting.");
    };
    $("inspect").hidden = !values.some(n => n<0) || revised || registry!=="all";
    $("inspect").onclick = () => inspect(values.find(n=>n<0),values.findIndex(n=>n<0));
    grid.append(element("span","Value","stub"), ...values.map((n,index) => {
      const b = element("button",String(n).replace("-","−"),"number");
      b.setAttribute("aria-label","Inspect value " + n);
      b.onclick=()=>inspect(n,index);
      return b;
    }));
    for (const field of ["count","buckets"]) {
      grid.append(element("span",field==="count" ? "Total" : "Histogram","stub"));
      for (const n of values) {
        const wrong = field==="count" && registry==="all" && !revised && n<0;
        grid.append(element("span",wrong ? "Extra" : n>=0 ? "Count" : "Skip","cell " + (wrong ? "wrong" : n>=0 ? "keep" : "drop")));
      }
    }
    return grid;
  }
  function details(row) {
    if (key() === "timer") {
      const difference = row.to.count - row.to.buckets;
      if (difference) return [
        difference === 1 ? "The timer counts one extra event" : "The timer counts " + difference + " extra events",
        "The timer counts negative values. Its histogram skips them."
      ];
      if (row.id === "default" && !revised) return ["The registry hides the mismatch","The registry drops negatives. Choose Accept all to check the timer itself."];
      if (revised) return ["The counts agree","The timer filters negatives before either counter sees them."];
      return ["The counts agree on this input","There are no negative values here. Try the mixed input with a registry that accepts every value."];
    }
    if (key() === "limit" && row.state==="test_gap") return ["The fix works. The test is missing.",row.reason];
    if (key() === "time" && row.state==="behavior_gap") return ["The driver rejects a finite timestamp","The earliest finite timestamp is one nanosecond before the infinity sentinel. This guard rejects both."];
    if (key() === "lease" && row.state==="exception") return ["Keep this difference",row.reason];
    if (key() === "chat" && row.state==="behavior_gap") return row.to.visible === 0
      ? ["The job finished, but the result disappeared","A stale tab replaced the answer on the next send. The callback has no saved job ID to update."]
      : ["The next request carries two answers","After reconnection a partial draft was inserted beside the stored answer."];
    return [statuses[row.state],row.reason];
  }
  const display = (v) => v === undefined ? "Unknown" : JSON.stringify(v);
  function showRow(row) {
    selected = row.id;
    $("probe").value = selected;
    const [title,why] = details(row);
    $("summary").textContent = title;
    $("reason").textContent = why;
    const timer = key()==="timer";
    $("counts").hidden = !timer;
    $("counts").textContent = timer ? row.to.count + " counted · " + row.probe.expected.count +
      " expected · " + (row.to.count-row.probe.expected.count) + " extra" : "";
    $("event").hidden = $("inspect").hidden = true;
    if (timer && location.protocol.startsWith("http")) {
      const query = new URLSearchParams({
        registry: row.probe.input.registry, version: revised ? "revised" : "first",
        probe: row.id
      });
      history.replaceState(null,"",location.pathname+"?"+query+"#timer");
    }
    $("diagram").replaceChildren();
    if (key()==="timer") $("diagram").append(matrix(row));
    else {
      const pre = element("pre",JSON.stringify(row.probe.input,null,2));
      pre.tabIndex = 0;
      $("diagram").append(element("strong","Input"),pre);
    }
    $("fields").replaceChildren();
    for (const [field,value] of Object.entries(row.probe.expected)) {
      const tr = element("tr"), name = element("th",field);
      name.scope = "row";
      tr.append(name,element("td",display(value)));
      for (const actual of [row.from,row.to]) {
        const observed = read(actual,field), td = element("td");
        td.append(element("span",display(observed),observed !== undefined && !same(observed,value) && row.state!=="exception" ? "value" : ""));
        tr.append(td);
      }
      $("fields").append(tr);
    }
    for (const item of $("rows").children) item.setAttribute("aria-current",String(item.dataset.id===selected));
  }
  function render(reset=false) {
    const example = key()==="local" ? null : examples[key()];
    current = example ? example.build(revised) : localReport;
    const r = current.rule;
    $("question").textContent = key()==="timer" ? "Which values count?" : "Replay a review rule";
    if (key()!=="timer" && location.protocol.startsWith("http")) {
      history.replaceState(null,"",location.pathname+(example ? "#"+key() : ""));
    }
    $("source").textContent = r.source;
    $("target").textContent = r.target;
    $("expectation").textContent = r.expectation;
    $("origin").textContent = example
      ? "Illustrative replay based on a public review. No upstream code runs here."
      : (r.reviewer ? "Local report. Reviewer alias supplied by file: " + r.reviewer : "Unapproved local draft.");
    $("citation").hidden = !example;
    if (example) $("citation").href = sourceURL + example.url;
    rows = r.probes.map(probe => inspect(current,probe));
    $("rows").replaceChildren();
    $("probe").replaceChildren();
    for (const row of rows) {
      const option = element("option",inputName(row.id));
      option.value = row.id;
      $("probe").append(option);
      const item = element("button",undefined,"row");
      item.type = "button";
      item.dataset.id = row.id;
      item.append(element("span",inputName(row.id)),element("code",JSON.stringify(row.probe.input)),element("span",statuses[row.state],row.state));
      item.onclick = () => {
        showRow(row);
        $("probe").focus({preventScroll:true});
        document.querySelector(".bench").scrollIntoView({block:"start"});
      };
      $("rows").append(item);
    }
    $("switches").replaceChildren();
    if (example && example.variants.length) {
      const group = element("fieldset"), options = element("div",undefined,"switch");
      group.append(element("legend",key()==="limit" ? "Test coverage" : "Target version"),options);
      example.variants.forEach((v,i) => {
        const b = element("button",v);
        b.type="button";
        b.setAttribute("aria-pressed",String(revised===Boolean(i)));
        b.onclick = () => {
          if (revised===Boolean(i)) return;
          revised = Boolean(i);
          render();
          $("switches").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
        };
        options.append(b);
      });
      $("switches").append(group);
    }
    const totals = [];
    for (const [state,name] of Object.entries(statuses)) {
      const count = rows.filter(row => row.state === state).length;
      if (count) totals.push(name + " · " + count);
    }
    $("totals").textContent = totals.join("   /   ");
    $("export").disabled = !rows.some(row => usable(row.state));
    $("export").title = $("export").disabled ? "Resolve incomplete evidence before exporting a test" : "";
    const active = reset ? null : rows.find(row => row.id===selected);
    showRow(active || rows.find(row=>row.state!=="verified") || rows[0]);
  }
  function warning(target,err) {
    const msg = err instanceof SyntaxError ? "Invalid JSON. Check the syntax and try again." : err.message || "Cannot open this report.";
    target.hidden = false;
    target.textContent = msg;
  }
  function openLocal(report) {
    $("message").hidden=true;
    $("local").hidden = false;
    localReport = report;
    $("example").value = "local";
    revised=false;
    render(true);
  }
  function download(name,type,text) {
    const url = URL.createObjectURL(new Blob([text],{type}));
    const link = element("a");
    link.href = url; link.download = name;
    document.body.append(link); link.click(); link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function testScript(cases) {
    return [
      "# Supply a trusted rule_target.py with observe(inputs) next to this file.",
      "import json", "", "import pytest", "", "from rule_target import observe", "",
      "CASES = json.loads(" + JSON.stringify(JSON.stringify(cases)) + ")", "",
      '@pytest.mark.parametrize("case, inputs, expected", CASES)',
      "def test_review_rule(case, inputs, expected):",
      "    actual = observe(inputs)",
      "    assert type(actual) is dict, case",
      "    for field, value in expected.items():",
      "        assert field in actual, (case, field)",
      "        assert type(actual[field]) is type(value), (case, field)",
      "        if type(value) is list:",
      "            assert all(type(n) is int for n in actual[field]), (case, field)",
      "        assert actual[field] == value, (case, field)", ""
    ].join("\n");
  }
  $("expand").onclick=()=>{
    $("observations").hidden = !$("observations").hidden;
    $("expand").setAttribute("aria-expanded",String(!$("observations").hidden));
    $("expand").textContent = $("observations").hidden ? "All fields" : "Hide fields";
  };
  $("example").onchange=()=>{ $("message").hidden=true; revised=false; render(true); };
  $("probe").onchange=()=>showRow(rows.find(row=>row.id===$("probe").value));
  $("open").onclick=()=>$("upload").click();
  $("upload").onchange=async()=>{
    const file = $("upload").files[0];
    $("upload").value="";
    if (!file) return;
    try {
      check(file.size <= LIMIT,"File too large. Select a report under 64 KiB.");
      const raw = new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());
      openLocal(parseReport(raw));
    } catch(err) {warning($("message"),err);}
  };
  $("edit").onclick=()=>{
    $("error").hidden = true;
    const formatted = JSON.stringify(current,null,2);
    $("json").value = bytes(formatted) <= LIMIT ? formatted : JSON.stringify(current);
    $("editor").showModal();
    $("json").focus();
  };
  $("apply").onclick=(ev)=>{
    ev.preventDefault();
    try {
      const doc = parseReport($("json").value);
      openLocal(doc);
      $("editor").close();
    } catch(err) {warning($("error"),err); $("json").focus();}
  };
  $("save").onclick=()=>download("review.json","application/json",JSON.stringify(current));
  $("export").onclick=()=>{
    const cases = rows.filter(row=>usable(row.state) && (key()!=="timer" || row.id===selected))
      .map(row=>[row.id,row.probe.input,row.probe.expected]);
    if (!cases.length) return;
    $("review-count").textContent = key()==="timer"
      ? "Selected input · " + inputName(selected) + " · 1 of " + rows.length
      : "Included inputs: " + cases.length + " of " + rows.length + ". Exceptions and unverified inputs are excluded.";
    $("preview").textContent=JSON.stringify(cases,null,2);
    $("preview").tabIndex=0;
    $("confirm").checked = false;
    $("download").disabled=true;
    $("confirm").onchange=()=>{ $("download").disabled=!$("confirm").checked; };
    $("download").onclick=()=>{
      if ($("confirm").checked) download("test_review_rule.py","text/plain",testScript(cases));
    };
    $("review").showModal();
  };
  const initial = location.hash.slice(1);
  if (own(examples, initial)) $("example").value=initial;
  if (key()==="timer") {
    const query = new URLSearchParams(location.search);
    revised = query.get("version")==="revised";
    selected = query.get("registry")==="filtered" ? "default" : "mixed";
    if (["zero","positive","negative"].includes(query.get("probe"))) selected=query.get("probe");
  }
  render();
})();
