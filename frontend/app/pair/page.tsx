import { redirect } from "next/navigation";

export default async function Pair({
  searchParams,
}: {
  searchParams: Promise<{ build?: string | string[] }>;
}) {
  const { build } = await searchParams;
  const preset = typeof build === "string" && ["base", "105", "106", "both"].includes(build);
  redirect("/pair/index.html" + (preset ? "?build=" + build : ""));
}
