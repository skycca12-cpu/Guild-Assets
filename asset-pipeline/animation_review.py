"""Validate the motion review evidence required in addition to automatic file QA."""
from itertools import chain

RULESET = "motion-v1"
PHASES = ("preparation", "action", "completion")
CHECKS = ("anatomy", "identity", "propFree", "zoomed", "native", "gif")


def meaningful(text):
    return isinstance(text, str) and bool(text.strip())


def validate_motion(evidence, frames):
    if not isinstance(evidence, dict) or evidence.get("ruleset") != RULESET:
        return [f"{RULESET} 동작 설계·검수 기록 필요"]
    issues = []
    fields = {
        "reference": "원화·종족 레퍼런스",
        "mechanics": "해부학·지지점·무게중심",
        "criterion": "행동별 합격 기준",
        "redraw": "다시 그린 관절·윤곽·명암",
    }
    for field, label in fields.items():
        if not meaningful(evidence.get(field)):
            issues.append(f"{label} 기록 필요")
    phases = evidence.get("phases")
    valid_phases = isinstance(phases, list) and all(
        isinstance(phase, dict) and meaningful(phase.get("phase")) and meaningful(phase.get("notes")) and
        isinstance(phase.get("frames"), list) and phase["frames"] and
        all(type(index) is int for index in phase["frames"])
        for phase in phases
    )
    if (not valid_phases or tuple(phase["phase"] for phase in phases) != PHASES
        or list(chain.from_iterable(phase["frames"] for phase in phases)) != list(range(1, frames+1))):
        issues.append("준비·중간·완료 단계 및 전체 프레임 배정 확인 필요")
    checks = evidence.get("checks")
    for key in CHECKS:
        check = checks.get(key) if isinstance(checks, dict) else None
        if not isinstance(check, dict) or check.get("passed") is not True or not meaningful(check.get("notes")):
            issues.append(f"{key} 검수 통과 기록 필요")
    return issues
