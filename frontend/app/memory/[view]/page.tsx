import { notFound } from "next/navigation";
import { MemoryIntegritySurface, memoryViews } from "@/components/memory-integrity-surface";

export function generateStaticParams() {
  return memoryViews.map(([view]) => ({ view }));
}

export default async function MemoryViewPage({ params }: { params: Promise<{ view: string }> }) {
  const { view } = await params;
  if (!memoryViews.some(([slug]) => slug === view)) notFound();
  return <MemoryIntegritySurface active={view} />;
}
