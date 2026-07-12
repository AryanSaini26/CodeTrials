import { ChangeShell } from "@/components/change/change-shell";
import { ScannerEvidencePanel } from "@/components/change/panels";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata = {
  title: "Scanner Evidence — CodeTrials Change Assurance",
  description:
    "Snyk, SonarQube, Semgrep, GitHub Code Scanning, CodeQL, and Dependabot status as source-free evidence.",
};

export default function ChangeScannersPage() {
  return (
    <ChangeShell
      active="/change/scanners"
      title="External scanner evidence"
      description="CodeTrials ingests scanner status buckets as evidence. It does not run, replace, or compete with scanners."
    >
      <div className="grid gap-4 lg:grid-cols-[1.2fr_.8fr]">
        <ScannerEvidencePanel />
        <Card>
          <CardHeader>
            <CardTitle>Evidence bridge boundary</CardTitle>
          </CardHeader>
          <CardBody>
            <p>
              Scanner outputs are reduced to source-free categories: scanner type, status bucket,
              issue-count bucket, severity bucket, freshness bucket, and artifact hashes.
            </p>
            <p className="mt-3">
              No raw findings, code snippets, diffs, paths, repository names, URLs, emails, logs, or
              secrets are rendered.
            </p>
          </CardBody>
        </Card>
      </div>
    </ChangeShell>
  );
}
