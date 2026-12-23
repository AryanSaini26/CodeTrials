// These are trusted local adapters. No customer code, broker traffic or deposits.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const cases = JSON.parse(readFileSync(0, "utf8"));
const [choice, engine] = process.argv.slice(2);
const models = {
  float: (v, b) => Math.max(1, Math.round(v * (1 + b / 10000) * 100)),
  early: (v, b) => Math.max(1, Math.round(Math.round(v * 100) * (1 + b / 10000))),
  truncate: (v, b) => Math.max(1, Math.trunc(v * (1 + b / 10000) * 100))
};
const fn = choice === "ledger" ? (await import(pathToFileURL(engine))).quoteCents : models[choice];
console.log(JSON.stringify(cases.map(([v, b]) => fn(Number(v), b))));
