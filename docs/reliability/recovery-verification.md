# Recovery Verification

Recovery verification checks whether public-safe evidence indicates an incident is recovered,
not verified, or still requires recovery. It records verification signals, blocking reasons,
evidence hashes, and limitations.

Fixture and demo scenarios can mark recovery as verified when a linked release, known failure
mode, and safe recovery option align. A regression-still-failing bucket produces a blocking
not-verified result.

This is not production monitor authority. Owning teams must validate live recovery with trusted
monitoring and incident processes.

