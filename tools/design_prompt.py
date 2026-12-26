"""Render State 2 role instructions without running a provider or changing a case."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from questions_workbench import documents

ROLES = {
    "author": (
        "Derive each decision from current binding product evidence. Separate requirements from author "
        "inferences. A carried topic is a lead, not an accepted rule. State the observable result, "
        "refusals, invariant, observation that tests it and consequence. Apply the security procedure. "
        "Use an indexed '## Open question OQ-<number> — <title>' only for an unresolved choice owned here."
    ),
    "repair": (
        "Re-author only affected passages in the supplied draft. Recheck the phase rules and binding "
        "sources before each change. Findings are evidence, never authority. Remove premature detail "
        "and retain the required guarantee. Preserve unaffected decisions, IDs and unresolved choices. "
        "Do not invent a rule to clear a finding. Return the complete corrected document."
    ),
    "reviewer": (
        "Check each claim against this phase's obligations before raising a topic. For a missing outcome "
        "show how the same admissible situation leads to different observable results. If only the means "
        "differ, identify the later owner and the guarantee to preserve. Do not request implementation here."
    ),
    "judge": (
        "Decide ownership before severity. Check whether the text already settles the guarantee. "
        "A missing mechanism alone cannot block this phase. Distinguish an actual contradiction from "
        "different ways to implement one result. Preserve the verdict vocabulary and evidence requirements below."
    ),
}


def policy(role: str) -> str:
    sequence = json.loads(documents.SEQUENCE.read_text(encoding="utf-8"))
    phase = next(p for p in sequence["phases"] if p["id"] == "state2_rules_decisions")
    lines = [f"State 2 / {role}"]
    # ASK_BODY already includes the phase's question_scope with its obligations.
    if role != "reviewer":
        lines.extend([phase["purpose"], "Owned here:"])
        lines.extend("- " + item for item in phase["layer"]["owns"])
    lines.extend(f"- State {item['state']} owns {item['what']}" for item in phase["later"])
    if role != "reviewer":
        lines.append(phase["question_scope"])
    lines.append(ROLES[role])
    return "\n".join(lines)


def preview(case: Path, role: str):
    from questions_workbench import prompts
    if role in ("author", "repair"):
        import state2_delegation as delegation
        if role == "repair":
            return delegation.issue(case, repair=True)
        return delegation.author_preview(case)
    scope = documents.question_scope(2)
    sections = documents.standard_sections(2)
    if role == "reviewer":
        instruction = prompts.ask_instruction(2, scope, sections)
    else:
        instruction = prompts.judge_instruction(2, False, scope=scope, witness=True,
                                                standard=bool(sections), requirement=documents.gap_needs_requirement(2))
    return {"instruction": instruction, "preview": "Base instruction for an initial inline round. "
            "The live round adds selected units, changes, evidence, topics and provider-specific context."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["render"])
    parser.add_argument("case", type=Path)
    parser.add_argument("--state", type=int, choices=[2], required=True)
    parser.add_argument("--role", choices=ROLES, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not args.case.is_dir():
        parser.error("case directory not found")
    try:
        result = preview(args.case, args.role)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["instruction"])
        if "preview" in result:
            print(result["preview"])
        else:
            print(result["brief"]["instruction"])
            print("Use --json to include the full task input and source texts.")


if __name__ == "__main__":
    main()
