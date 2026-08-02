import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

const path = process.argv[2];
if (!path) process.exit(2);
const vector = JSON.parse(readFileSync(path, "utf8"));
const expected = vector.canonical_hash;
delete vector.canonical_hash;

const stable = (value) => {
  if (Array.isArray(value)) return `[${value.map(stable).join(",")}]`;
  if (value !== null && typeof value === "object") {
    return `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}:${stable(value[key])}`).join(",")}}`;
  }
  return JSON.stringify(value);
};

const observed = createHash("sha256").update(stable(vector)).digest("hex");
process.stdout.write(observed === expected ? "VERIFIED\n" : "FAILED\n");
process.exit(observed === expected ? 0 : 1);
