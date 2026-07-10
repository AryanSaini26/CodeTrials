import { LaunchClient } from "../../sdk/typescript/src/launch.js";

async function main() {
  const launch = new LaunchClient({ baseUrl: "http://127.0.0.1:8765" });
  await launch.createLaunchIntake("appsec");
  await launch.scoreLaunchIntake();
  await launch.generateLaunchScope("github-mcp-ci");
  await launch.generateMutualActionPlan("14-day");
  await launch.generateSuccessCriteria("github-mcp-ci");
  await launch.buildLaunchAssessment();
  await launch.generateLaunchProposal("design-partner");
  await launch.generateLaunchEmail("appsec");
  await launch.generateLaunchLinkedin("platform_lead");
  await launch.generatePilotSummary();
  await launch.draftCaseStudy("local_demo");
  const readiness = await launch.getLaunchReadiness();
  console.log(readiness.state);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
