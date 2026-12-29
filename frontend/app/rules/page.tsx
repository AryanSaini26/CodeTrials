import { redirect } from "next/navigation";

export default async function ReviewRules({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { registry, version, probe } = await searchParams;
  const query = new URLSearchParams();
  if (registry === "filtered" || registry === "all") query.set("registry", registry);
  if (version === "revised" || version === "first") query.set("version", version);
  if (typeof probe === "string" && ["zero", "positive", "negative"].includes(probe))
    query.set("probe", probe);
  redirect("/rules/index.html" + (query.size ? "?" + query : ""));
}
