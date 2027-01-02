const by = id => document.getElementById(id)
const out=by('output')
const meta=new Set(['properties','system-out','system-err'])
function requireValid(ok,message='Use complete JUnit reports with unique classname and name pairs.') {
  if(!ok) throw Error(message)
}
export function read(text) {
  requireValid(!/<!DOCTYPE|<!ENTITY|<\?xml-stylesheet|\uFFFD/i.test(text))
  const xml=new DOMParser().parseFromString(text,'application/xml')
  requireValid(!xml.querySelector('parsererror'))
  const tests=new Map()
  function visit(suite,depth) {
    requireValid(depth<=32 && ['testsuite','testsuites'].includes(suite.tagName) && !suite.namespaceURI)
    const counts={tests:0,failures:0,errors:0,skipped:0,disabled:0}
    for(const child of suite.children) {
      requireValid(!child.namespaceURI)
      if(meta.has(child.tagName)) continue
      if(child.tagName!=='testcase') {
        const sub=visit(child,depth+1)
        for(const key in counts) counts[key]+=sub[key]
        continue
      }
      requireValid(suite.tagName==='testsuite')
      const id=['classname','name'].map(k=>child.getAttribute(k)?.trim())
      const key=JSON.stringify(id)
      requireValid(id.every(Boolean)&&!tests.has(key))
      requireValid((child.getAttribute('status')??'run')==='run' &&
        !['result','skipped','disabled','error','failure','outcome'].some(k=>child.hasAttribute(k)))
      const flags=[...child.children].filter(c=>!meta.has(c.tagName))
      requireValid(flags.length<=1 && flags.every(c=>!c.namespaceURI &&
        ['failure','error','skipped','flakyFailure','flakyError'].includes(c.tagName)),
        'Unsupported retry or outcome format. Try the CLI with the original reports.')
      const state=flags[0]?.tagName??'passed'
      tests.set(key,state)
      counts.tests++
      if(state==='failure') counts.failures++
      if(state==='error') counts.errors++
      if(state==='skipped') counts.skipped++
    }
    for(const [name,value] of Object.entries(counts)) {
      const declared=suite.getAttribute(name)
      requireValid(declared===null || (/^\d+$/.test(declared) && Number(declared)===value),
        'Declared suite totals differ from the testcase rows. Export all tests.')
    }
    return counts
  }
  requireValid(visit(xml.documentElement,0).tests>0)
  return tests
}
function add(parent,tag,text) {
  const el=document.createElement(tag)
  el.textContent=text
  parent.append(el)
  return el
}
let version=0
function clear() {
  by('error').textContent=''
  out.replaceChildren()
  return ++version
}
function banner(label,title,detail) {
  const a=add(out,'article','')
  add(a,'small',label)
  add(a,'strong',title)
  add(a,'p',detail)
}
function rows(pairs) {
  const table=add(out,'table','')
  for (const [k,v] of pairs) {
    const row=table.insertRow()
    add(row,'th',k).scope='row'
    add(row,'td',v)
  }
}
function install() {
  const link=add(out,'a','Add the advisory check →')
  link.href='#install'
}
by('sample').onclick=async()=>{
  const v=clear()
  by('old').value=by('new').value=''
  by('runs').value='unknown'
  try {
    const res=await fetch(new URL('black.json',import.meta.url),{credentials:'omit'})
    const {upstream,pin_only_probe:pin,regenerated_probe:regen}=await res.json()
    if(v!==version) return
    banner('Saved CI replay · Black #5819',regen.lost_clean_passes+' changed examples',
      'All '+upstream.baseline.tests+' selected tests passed on both revisions. Regenerating the Unicode width table changed how two flag strings wrapped.')
    rows([['Selected tests passed',upstream.candidate.clean_passes+' / '+upstream.baseline.tests],
      ['Extra examples unchanged · pin alone',pin.candidate.clean_passes+' / '+pin.baseline.tests],
      ['Unchanged · regenerated table',regen.candidate.clean_passes+' / '+regen.baseline.tests]])
    add(out,'p','The dependency pin alone preserved the output. Review the generated table before a release. The six probes were chosen after observing the change.')
    add(out,'a','Inspect the public CI run ↗').href='https://github.com/AryanSaini26/CodeTrials/actions/runs/53045848003/job/164256156035'
    add(out,'p','')
    install()
  } catch {if(v===version) by('error').textContent='Could not load the saved replay. Try again.'}
}
for (const id of ['old','new','runs']) by(id).onchange=()=>{clear();add(out,'p','Select both reports, then choose Compare reports.')}
by('run').onclick=async()=>{
  const v=clear()
  try {
    const [a,b]=await Promise.all(['old','new'].map(async id=>{
      const file=by(id).files[0]
      requireValid(file && file.size<=4*1024*1024,'Choose two XML reports up to 4 MiB each.')
      return read(await file.text())
    }))
    if(v!==version) return
    compare(a,b,by('runs').value)
  } catch(e) {if(v===version) by('error').textContent=e.message}
}
by('copy').onclick=async()=>{
  try {
    await navigator.clipboard.writeText(by('yaml').textContent)
    by('status').textContent='Copied. Update both paths and step IDs.'
  } catch {by('status').textContent='Select the YAML above and copy it manually.'}
}
by('sample').click()

function compare(a,b,runs,example=false){
    let clean=0,lost=0,removed=0,added=0
    const changes=[]
    for(const [key,state] of a) {
      if(!b.has(key)) removed++
      if(state==='passed') {
        clean++
        if(b.get(key)!=='passed') {
          lost++
          changes.push(JSON.parse(key).join(' · ')+' → '+(b.get(key)??'removed'))
        }
      }
    }
    requireValid(clean,'The original report needs a clean pass.')
    for(const key of b.keys()) if(!a.has(key)) added++
    const reason={no:'Runner failure reported.',unknown:'Runner status unknown. Check both exits.',yes:'Both runners reported success.'}
    const failures=[...b.values()].filter(x=>['error','failure'].includes(x)).length
    const review=lost||added||removed||failures||runs==='no'
    banner(example?'Fictional example':'Local comparison',review?'Review this change':'Clean passes retained',reason[runs])
    const totals=[['Original clean passes',clean],['Lost clean passes',lost],['Added IDs',added],['Removed IDs',removed],
      ['Candidate failures or errors',failures]]
    rows(totals)
    const preview=add(out,'details','')
    add(preview,'summary','Preview a Markdown summary without test names')
    const lines=[example?'**JUnit comparison (fictional example)**':'**JUnit comparison**',reason[runs],'',...totals.map(([k,v])=>'- '+k+': '+v)]
    const markdown=lines.join('\n')
    add(preview,'code',markdown).style.display='block'
    const copy=add(preview,'button','Copy Markdown')
    const status=add(preview,'p','')
    status.setAttribute('role','status')
    copy.onclick=async()=>{
      try{
        await navigator.clipboard.writeText(markdown)
        status.textContent='Copied counts and runner status.'
      }catch{status.textContent='Select the summary above to copy it manually.'}
    }
    if(lost) {
      const details=add(out,'details','')
      add(details,'summary','Inspect up to 20 lost tests locally')
      add(details,'pre',changes.slice(0,20).join('\n'))
    }
    add(out,'p','A missing clean test counts as both lost and removed. A skip or flaky pass also loses a clean pass.')
    install()
}
by('inventory').onclick=()=>{
  clear()
  by('old').value=by('new').value=''
  by('runs').value='unknown'
  const suite=name=>read('<testsuite tests="2"><testcase classname="shop" name="cart"/><testcase classname="shop" name="'+name+'"/></testsuite>')
  compare(suite('checkout'),suite('help'),'yes',true)
}
window.addEventListener('pagehide',()=>{
  clear()
  by('old').value=by('new').value=''
})
window.addEventListener('pageshow',e=>{if(e.persisted)by('sample').click()})
