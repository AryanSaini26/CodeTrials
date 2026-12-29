import {records} from "./records.mjs";

const byId = (id) => document.getElementById(id);
const source = "https://github.com/AryanSaini26/CodeTrials/tree/main/";
const cases = {
  priority: {
    title:"Job priority", input:"priority", runs:["lost","kept"],
    note:"The ticket ID must survive every read. Priority must survive the return to the newer worker. The attempt number can change.",
    buttons:["Preserve priority", "Restore original worker"]
  },
  plan: {
    title:"Test plan", input:"plan", runs:["extra","strict"],
    note:"This uses the real CodeTrials reader. The extra field is hypothetical. The released Stratum plan still contains exactly five fields.",
    buttons:["Keep five fields", "Add explanation"]
  },
  ticket: {
    title:"Billing approval", input:"ticket", runs:["dropped","routed"],
    note:"Both workers must preserve the assigned team, pending request and a single acknowledgement. A failed control stops the comparison.",
    buttons:["Save the team", "Drop the team"]
  },
  budget: {
    title:"Token budget", input:"usage", runs:["sdk"],
    note:"The SDK must preserve the conversation ID, all 21 tokens and the decision to block another request. No model or network call was needed during replay."
  }
};
const stories = {
  lost: {
    files: ["old_job","new_job"],
    heading:"An urgent ticket comes back as normal.",
    detail:"Both releases can read the ticket. The older worker drops its priority when saving a retry, so the newer worker restores the default.",
    steps:[["New worker saves","urgent","Attempt 1"],["Old worker retries","missing","Attempt 2","fail"],["New worker resumes","normal","Priority changed","fail"]]
  },
  kept: {
    files: ["preserving_job","new_job"],
    heading:"The retry keeps the urgent priority.",
    detail:"The older worker now carries the priority field into the next save. The attempt count still increases, as expected.",
    steps:[["New worker saves","urgent","Attempt 1"],["Old worker retries","urgent","Attempt 2"],["New worker resumes","urgent","Priority preserved","ok"]]
  },
  extra: {
    files:["plan_reader","proposed_plan"],
    heading:"One extra field stops the test plan.",
    detail:"The proposed writer adds an explanation. Its own reader accepts the plan, but the previous reader rejects unfamiliar fields before any test runs.",
    steps:[["Current plan","5 fields","Two selected tests"],["Proposed plan","6 fields","Explanation added"],["Previous reader","Rejected","Unexpected field","fail"]]
  },
  strict: {
    files:["plan_reader","plan_reader"],
    heading:"Both readers accept the current plan.",
    detail:"Keep the explanation outside the execution request. The five-field plan passes both readers without changing the existing contract.",
    steps:[["Current plan","5 fields","Two selected tests"],["Proposed plan","5 fields","Explanation removed"],["Previous reader","Accepted","Two selected tests","ok"]]
  },
  dropped: {
    files:["ticket","broken_ticket"],
    heading:"A restart loses the assigned team.",
    detail:"The same worker can approve a billing ticket in memory, but it forgets the team when it saves. Fix this control before comparing versions.",
    steps:[["Before restart","Billing","One approval pending"],["Saved state","Missing","Team omitted","fail"],["After restart","0 replies","Approval stalled","fail"]]
  },
  routed: {
    files:["ticket","ticket"],
    heading:"Billing can finish the same request.",
    detail:"Saving the team restores the link between the ticket and its pending approval. A fixed local tool records exactly one acknowledgement.",
    steps:[["Before restart","Billing","One approval pending"],["Saved state","Billing","Team retained"],["After restart","1 reply","Approval completed","ok"]]
  },
  sdk: {
    heading:"Both releases enforce the budget.",
    detail:"Pydantic AI 2.84.0 and 2.85.0 restore a conversation that uses older field names. Even after a retry, both block a new request under a 20-token limit.",
    steps:[["Stored usage","15 + 6","Input and output tokens"],["After restore","21 total","Limit of 20 tokens"],["Next request","Blocked","Expected decision","ok"]]
  }
};
const labels = {changed:"Changed", rejected:"Rejected", passed:"Passed", failed:"Failed", inconclusive:"Inconclusive", excluded:"Excluded", blocked:"Blocked"};
const stages = {read:"Read", retry:"Retry", restore:"Restore", policy:"Policy", prepare:"Save"};
const tone = (result) => ({changed:"fail", failed:"fail", rejected:"fail",passed:"ok",inconclusive:"warn"}[result] || "");
const element = (tag, content) => {
  const node = document.createElement(tag);
  node.textContent = content;
  return node;
};
let selected = "priority";
let choice = 0;
function render(){
  const sample = cases[selected];
  const key = sample.runs[choice];
  const story = stories[key];
  const report = records[key];
  for(const a of byId("cases").querySelectorAll("a")){
    if(a.hash === "#"+selected) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  byId("status").textContent = labels[report.status];
  byId("status").className = tone(report.status);
  byId("source").textContent = (story.files?"Controlled example":"Recorded SDK check")+" / "+sample.title;
  byId("heading").textContent = story.heading;
  byId("detail").textContent = story.detail;
  byId("note").textContent = sample.note;
  byId("limit").textContent = key === "sdk"
    ? "One synthetic conversation, two pinned environments and six paths. Other releases and inputs need their own checks."
    : selected === "ticket" ? "A synthetic simulation with a fixed local tool. It does not run an agent SDK."
    : selected === "priority" ? "The failing input reduces to a ticket ID and its urgent priority. This case only checks workers that save during a retry."
    : "These plans are read once, so the retry paths are excluded.";
  byId("trace").replaceChildren(...story.steps.map(([stage,value,note,style])=>{
    const line=document.createElement("li");
    line.className=style || "";
    line.append(element("b",stage),element("strong",value),element("span",note));
    return line;
  }));
  const toggle = byId("switch");
  toggle.hidden=!sample.buttons;
  toggle.textContent=sample.buttons?.[choice] || "";
  byId("matrix").replaceChildren(...report.routes.map(({route,status,stage})=>{
    const line = document.createElement("tr");
    const result = element("td",labels[status]);
    result.className=tone(status);
    const name=element("th",route.replaceAll("-"," → "));
    name.scope="row";
    line.append(name,result,element("td",stages[stage]));
    return line;
  }));
  byId("proof").href=source+(story.files?"examples/rollback/"+sample.input+".json":"benchmarks/rollback/pydantic-ai.json");
  byId("proof").textContent=story.files?"View fixture":"View recorded run";
  byId("cmd").textContent=story.files
    ? "uv run --frozen codetrials rollback examples/rollback/"+sample.input+".json --old examples/rollback/"+story.files[0]+".py --new examples/rollback/"+story.files[1]+".py"
    : "uv run --frozen python examples/rollback/sdk.py";
  byId("message").textContent=story.files ? "This check exits "+({passed:0,failed:1,inconclusive:2}[report.status])+" for the selected example." : "On first use, uv downloads the pinned packages into two temporary environments.";
  byId("panel").hidden=false;
}
function navigate(){
  const key = location.hash.slice(1);
  if(Object.hasOwn(cases,key)){
    selected=key;
    choice=0;
  }
  render();
}
byId("switch").addEventListener("click",()=>{choice=1-choice;render();});
byId("show").addEventListener("click",(event)=>{
  event.preventDefault();
  byId("paths").focus();
  byId("paths").scrollIntoView();
});
byId("copy").addEventListener("click",async()=>{
  const command=byId("cmd").textContent;
  try {
    await navigator.clipboard.writeText(command);
    if(command===byId("cmd").textContent) byId("message").textContent="Command copied.";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(byId("cmd"));
    const selection = getSelection();
    selection?.removeAllRanges();
    selection?.addRange(range);
    byId("message").textContent="Command selected. Use your device’s copy shortcut.";
  }
});
addEventListener("hashchange",navigate);
navigate();
