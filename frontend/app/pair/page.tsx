import { redirect } from "next/navigation";

export default async function Pair({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const query = new URLSearchParams();
  const allowed = {build:["base","105","106","both"], scale:["-2","0","1","2"], weight:["0.5","1","pi"]};
  for (const [key, options] of Object.entries(allowed)) {
    const value = params[key];
    if (typeof value === "string" && options.includes(value)) query.set(key, value);
  }
  redirect("/pair/index.html" + (query.size ? "?" + query : ""));
}
