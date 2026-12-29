import { redirect } from "next/navigation";

export default async function Replay({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const query = new URLSearchParams();
  const allowed = {
    case: ["preserve"],
    shape: ["stable","optional","required","rename"],
    when: ["relist_before","pending_refresh","pending_wait"],
    patch: ["base","1408","1415","1420"],
  };
  for (const [key, options] of Object.entries(allowed)) {
    const value = params[key];
    if (typeof value === "string" && options.includes(value)) query.set(key, value);
  }
  redirect("/rollout/index.html" + (query.size ? "?" + query : ""));
}
