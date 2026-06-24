"""Product-grade onboarding: detect a repo and scaffold starter config."""

from codetrials.onboarding.detect import RepoProfile, detect_profile
from codetrials.onboarding.generate import OnboardingResult, run_onboarding

__all__ = [
    "OnboardingResult",
    "RepoProfile",
    "detect_profile",
    "run_onboarding",
]
