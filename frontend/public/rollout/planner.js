/* Keep the browser subset in sync with codetrials.release.planner.
   A property is independent. Enumerate its allowed literals and one fresh
   representative for each remaining primitive class, never full products. */
(() => {
  "use strict";
  const own = Object.hasOwn;
  const record = v => v !== null && typeof v === "object" && !Array.isArray(v);
  const check = ok => { if (!ok) throw Error("Outside the supported schema subset"); };
  const scalar = v => v === null || ["string", "boolean"].includes(typeof v) || Number.isSafeInteger(v);
  const keys = (o, allowed) => {
    check(record(o) && Object.keys(o).every(k => allowed.includes(k)));
    for (const k of ["title", "description"]) check(!own(o,k) || typeof o[k] === "string");
  };
  function read(schema) {
    keys(schema, ["type","properties","required","additionalProperties","title","description"]);
    check(schema.type === "object" && new TextEncoder().encode(JSON.stringify(schema)).length <= 12288);
    const {properties = {},required = [],additionalProperties = true} = schema;
    check(record(properties) && Object.keys(properties).length <= 64);
    check(typeof additionalProperties === "boolean" ||
      (record(additionalProperties) && Object.keys(additionalProperties).length === 0));
    check(Array.isArray(required) && new Set(required).size === required.length &&
      required.every(k=>typeof k === "string" && own(properties,k)));
    for (const [key,p] of Object.entries(properties)) {
      check(!["$ref","$id","$schema","$dynamicRef","$recursiveRef"].includes(key));
      keys(p, ["type","const","enum","title","description","default"]);
      check(["number","integer","boolean","null","string"].includes(p.type));
      check(!own(p,"default") || scalar(p.default));
      check(!own(p,"const") || (!own(p,"enum") && scalar(p.const)));
      check(!own(p,"enum") || (Array.isArray(p.enum) && p.enum.length >= 1 &&
        p.enum.length <= 32 && p.enum.every(scalar)));
    }
    return {properties, required: new Set(required), open: additionalProperties !== false};
  }
  function accepts(c, k, value) {
    if (!own(c.properties,k)) return c.open;
    const p = c.properties[k];
    return (p.type === "integer" ? Number.isInteger(value) :
      p.type === "null" ? value === null : typeof value === p.type) &&
      (!own(p,"const") || p.const === value) && (!own(p,"enum") || p.enum.includes(value));
  }
  function representatives(pair, name) {
    const constants = [];
    for (const c of pair) {
      if (!own(c.properties,name)) continue;
      const prop = c.properties[name];
      if (own(prop,"const")) constants.push(prop.const);
      if (own(prop,"enum")) constants.push(...prop.enum);
    }
    let n = 1, s = "ok";
    while (constants.includes(n)) n++;
    while (constants.includes(s)) s += "_";
    return [...constants,n,s,null,false,true,0.5];
  }
  function solve(old, next) {
    const pair=[read(old),read(next)];
    const names = [...new Set(pair.flatMap(c=>Object.keys(c.properties)))].sort();
    let extra = "extra";
    while (names.includes(extra)) extra += "_";
    const partitions = new Map();
    for (const key of [...names,extra]) {
      const groups = new Map();
      for (const value of representatives(pair,key)) {
        const mask = Number(accepts(pair[0],key,value)) + 2 * Number(accepts(pair[1],key,value));
        if (!groups.has(mask)) groups.set(mask,value);
      }
      partitions.set(key,groups);
    }
    const separate = side => {
      const bit = 1 << side;
      const base = Object.create(null);
      const required = pair[side].required;
      for (const key of [...required].sort()) {
        const first = [...partitions.get(key)].find(([mask]) => mask & bit);
        check(first);
        base[key] = first[1];
      }
      if ([...pair[1-side].required].some(k=>!required.has(k))) return base;
      for (const needed of [true,false]) {
        for (const [k,options] of partitions) {
          if (required.has(k) === needed && options.has(bit)) {
            base[k] = options.get(bit);
            return base;
          }
        }
      }
      return null;
    };
    const required = names.filter(k=>pair.some(c=>c.required.has(k)));
    const shared = required.every(k=>partitions.get(k).has(3))
      ? Object.fromEntries(required.map(k=>[k,partitions.get(k).get(3)])) : null;
    return {upgrade:separate(0),rollback:separate(1),shared};
  }

  // Reject duplicate names, excessive depth and numbers that the browser could round.
  // The JSON parser verifies syntax first. The scan ignores quoted braces and digits.
  function parseDocument(raw) {
    const doc=JSON.parse(raw);
    const stack=[];
    const tokens=/"(?:[^"\\]|\\.)*"|[{}[\]]|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
    for (const token of raw.matchAll(tokens)) {
      const part=token[0];
      if (part==="{" || part==="[") stack.push(new Set());
      else if (part==="}" || part==="]") stack.pop();
      else if (part[0]==='"') {
        const value=JSON.parse(part);
        check(!/[\uD800-\uDFFF]/u.test(value));
        let i=token.index+part.length;
        while (i<raw.length && /\s/.test(raw[i])) i++;
        if (raw[i]===":") {
          const names=stack.at(-1);
          check(!names.has(value));
          names.add(value);
        }
      } else check(/^-?\d+$/.test(part) && Number.isSafeInteger(Number(part)));
      check(stack.length<=48);
    }
    return doc;
  }

  function parseCatalog(raw) {
    const doc=parseDocument(raw);
    check(record(doc) && Array.isArray(doc.tools) && doc.tools.length<=512 && doc.nextCursor==null);
    const tools=new Map();
    for (const t of doc.tools) {
      check(record(t) && typeof t.name==="string" && t.name && !tools.has(t.name));
      tools.set(t.name,t.outputSchema);
    }
    return tools;
  }
  function evaluate(schema, reply) {
    if (schema===undefined) return "accepted";
    const c=read(schema);
    if (reply===undefined) return "missing_structured";
    return [...c.required].every(k=>own(reply,k)) &&
      Object.entries(reply).every(([k,v])=>accepts(c,k,v)) ? "accepted" : "wrong_shape";
  }
  window.replyPlanner={solve,parseCatalog,parseDocument,evaluate};
})();
