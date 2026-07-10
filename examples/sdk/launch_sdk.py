"""Minimal CodeTrials Launch Kit SDK example."""

from __future__ import annotations

from codetrials_launch import LaunchClient


def main() -> None:
    launch = LaunchClient(repo_root=".")
    launch.create_launch_intake(profile="appsec")
    launch.score_launch_intake()
    launch.generate_launch_scope(profile="github-mcp-ci")
    launch.generate_mutual_action_plan(profile="14-day")
    launch.generate_success_criteria(profile="github-mcp-ci")
    launch.build_launch_assessment()
    launch.generate_launch_proposal(tier="design-partner")
    launch.generate_launch_email(persona="appsec")
    launch.generate_launch_linkedin(persona="platform_lead")
    launch.generate_pilot_summary()
    launch.draft_case_study(label="local_demo")
    readiness = launch.get_launch_readiness()
    print(readiness["state"])


if __name__ == "__main__":
    main()
