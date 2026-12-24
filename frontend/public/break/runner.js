importScripts("sql-wasm.js");
const ready = Promise.all([initSqlJs(), import("./engine.mjs")]);
onmessage = async ({ data }) => {
  try {
    const [SQL, { evaluate }] = await ready;
    postMessage(evaluate(SQL, ...data));
  } catch (e) {
    postMessage({ error: e.message });
  }
};
