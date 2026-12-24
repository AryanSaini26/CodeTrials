// Only fixed event names leave the device. No token, date, URL or score is sent.
export const sources = ["reddit", "hn", "linkedin", "github", "breakpoint", "other"];
export function channel(referrer) {
  try {
    const host = new URL(referrer).hostname;
    if (host === "news.ycombinator.com") return "hn";
    for (const [domain, label] of [
      ["reddit.com", "reddit"],
      ["linkedin.com", "linkedin"],
      ["github.com", "github"],
      ["breakpoint.games", "breakpoint"],
    ]) {
      if (host === domain || host.endsWith("." + domain)) return label;
    }
  } catch {
    /* No referrer. */
  }
  return "other";
}
export function enabled(env) {
  try {
    return (
      env.location.hostname === "aryansaini.dev" &&
      !env.navigator.webdriver &&
      !env.navigator.globalPrivacyControl &&
      env.navigator.doNotTrack !== "1" &&
      env.localStorage.getItem("skip-counts") !== "yes"
    );
  } catch {
    return false;
  }
}
export function send(env, name) {
  return env.fetch("/count/break_" + name, {
    method: "POST",
    headers: { "X-Site-Count": "1" },
    credentials: "omit",
    referrerPolicy: "origin",
    mode: "same-origin",
    keepalive: true,
  });
}
// Reserve locally before sending. Prefer a possible undercount on ambiguous
// network failure to double counting a successful request after a reload.
export async function once(env, milestone) {
  if (!["player", "solver", "finisher"].includes(milestone) || !enabled(env)) return;
  const key = "ct-once-v1-" + milestone;
  const record = async () => {
    if (!enabled(env) || env.localStorage.getItem(key)) return;
    env.localStorage.setItem(key, "1");
    const name = milestone === "player" ? "player_" + channel(env.document.referrer) : milestone;
    const result = await send(env, name);
    if (!result.ok) env.localStorage.removeItem(key);
  };
  try {
    if (env.navigator.locks) await env.navigator.locks.request(key, record);
    else await record();
  } catch {
    /* Counting must never interrupt a puzzle. */
  }
}
export function tested(env, data, starter, mismatch, complete) {
  if (JSON.stringify(data) === JSON.stringify(starter)) return;
  void once(env, "player");
  if (mismatch) {
    void once(env, "solver");
    if (complete) void once(env, "finisher");
  }
}
