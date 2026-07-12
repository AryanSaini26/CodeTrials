import { FileText } from "lucide-react";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import type { SampleReport } from "@/lib/data/types";

export function ReportCard({ report }: { report: SampleReport }) {
  return (
    <Card className="flex h-full flex-col">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-cyan" aria-hidden />
          {report.title}
        </CardTitle>
        <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase text-ink-muted">
          {report.label}
        </span>
      </CardHeader>
      <CardBody className="flex-1">
        <p>
          <span className="font-semibold text-ink">Who uses it. </span>
          {report.audience}
        </p>
        <p className="mt-2">
          <span className="font-semibold text-ink">What it proves. </span>
          {report.proves}
        </p>
      </CardBody>
      <div className="mt-4 border-t border-border pt-3">
        <span className="cursor-default text-sm text-cyan">View sample →</span>
      </div>
    </Card>
  );
}
