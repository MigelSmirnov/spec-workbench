"""The judge of the lint's suspicions (owner's decision 2026-12-08).

The lint reads English prose for data by its form, and one form is data in
one note and prose in the next: `1` in "step 1" and `1` in "a bound of 1"; a
list of three things and three members of a table. Its findings are of two
kinds (`certainty` on each finding):

- `certain` — the form alone decides (a literal equal to a home of the same
  kind, a restated enumeration, a path, a design reference): it blocks;
- `suspect` — the form only raises the question. A model reads the note,
  the finding and the rules (SPEC_STANDARD §15.2–15.3.1, decisions Q7 and Q9)
  and answers `data` with the home the value needs, or `not_data` with why.

A judgement is bound to the note's text (`note_sha`): an edited note is
judged again, so there is no list of exceptions to keep, only judgements
that live as long as the text they judged. A suspect without a judgement
blocks, so does one judged `data`, and so does one judged `not_data` until
the owner confirms it (owner's decision 2026-12-08: on Cabinet Kernel the
judge caught 91% of the data, and its misses were stable, not noise — so it
may block alone and may clear only with the owner). The confirmation is
bound to the same text; `confirm` previews a batch and its digest, and
records it only with that digest. The digest binds the preview; it is not
an identity credential, and an agent does not run `confirm --digest`. A pattern the judge keeps clearing across
cases belongs in the detector (signals.py), not in more calls.

The judgements live in `<case>/notes_authoring/judgements.json` on the case
branch: written by `tools/design_notes_judge.py`, read by the lint.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FILE = Path("notes_authoring") / "judgements.json"
SCHEMA = "spec_workbench_notes_judgements.v1"
VERDICTS = frozenset({"data", "not_data"})
# Where the data belongs, from a closed list: State 7 takes its way by it (notes_workbench.scenarios), and
# `form` and `home` are the judge's prose. A judgement from before 2026-12-27 names none; its finding is the author's.
HOME_KINDS = frozenset({"table", "model", "constant", "config", "existing", "drop"})
TOOLS = Path(__file__).resolve().parents[1]
STANDARD_SECTIONS = ("6.10", "15.2", "15.3", "15.3.1")


def note_sha(scope: str | None, text: str) -> str:
    return hashlib.sha256(f"{scope}\n{text}".encode("utf-8")).hexdigest()


def finding_key(finding: dict[str, Any]) -> str:
    """One finding of one note text: the note's digest and what was found."""
    what = [finding.get("rule"), finding.get("code"), finding.get("signal"),
            str(finding.get("value") or ""), finding.get("enum") or ""]
    if finding.get("evidence_sha"):  # a question over several notes: an edit of any of them asks again
        what.append(finding["evidence_sha"])
    return f"{finding.get('note_sha')}:{hashlib.sha256(json.dumps(what).encode()).hexdigest()[:16]}"


def load(project: Path) -> dict[str, dict[str, Any]]:
    path = project / FILE
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != SCHEMA:
        raise ValueError(f"{path}: schema_version must be {SCHEMA}")
    return dict(data.get("judgements") or {})


def write(project: Path, judgements: dict[str, dict[str, Any]]) -> Path:
    path = project / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": SCHEMA, "judgements": dict(sorted(judgements.items()))}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def apply(report: dict[str, Any], judgements: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The report with each suspect settled by its judgement: `not_data`
    reports, `data` and no judgement block. Summary recounted."""
    for finding in report["findings"]:
        if finding.get("certainty") != "suspect" or finding["severity"] != "block":
            continue
        judged = judgements.get(finding_key(finding))
        if judged is None:
            finding["judgement"] = "missing"
            finding.setdefault("edit", "python tools/design_notes_judge.py <case>  # judge the lint's suspicions")
            continue
        finding["judgement"] = {k: judged.get(k) for k in
                                ("verdict", "form", "reason", "home", "home_kind", "provider", "confirmed_at")}
        if judged.get("verdict") == "not_data":
            if judged.get("confirmed_at"):
                finding["severity"] = "report"
            else:
                finding["edit"] = "python tools/design_notes_judge.py confirm <case>  # the owner confirms not_data"
        elif judged.get("home"):
            finding["edit"] = judged["home"]
    summary = report["summary"]
    summary["blocks"] = sum(f["severity"] == "block" for f in report["findings"])
    summary["reports"] = sum(f["severity"] == "report" for f in report["findings"])
    summary["suspects_unjudged"] = sum(f.get("judgement") == "missing" for f in report["findings"])
    summary["not_data_unconfirmed"] = sum(
        isinstance(f.get("judgement"), dict) and f["judgement"].get("verdict") == "not_data"
        and not f["judgement"].get("confirmed_at") for f in report["findings"])
    return report


def unconfirmed(report: dict[str, Any], judgements: dict[str, dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """(key, judgement) of every current suspect judged not_data and not yet confirmed."""
    out = []
    for finding in report["findings"]:
        if finding.get("certainty") != "suspect":
            continue
        key = finding_key(finding)
        judged = judgements.get(key)
        if judged and judged.get("verdict") == "not_data" and not judged.get("confirmed_at"):
            out.append((key, judged))
    return sorted(out)


def batch_digest(batch: list[tuple[str, dict[str, Any]]]) -> str:
    """Binds a preview: the keys and the judge's reasons the owner read."""
    body = json.dumps([[key, judged.get("reason")] for key, judged in batch], ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def confirm(judgements: dict[str, dict[str, Any]], batch: list[tuple[str, dict[str, Any]]],
            digest: str) -> int:
    if digest != batch_digest(batch):
        raise ValueError("the digest does not match the current batch: preview it again")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for key, _ in batch:
        judgements[key] = {**judgements[key], "confirmed_at": stamp}
    return len(batch)


def pending(report: dict[str, Any], judgements: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Suspects without a judgement of their note's current text."""
    return [f for f in report["findings"]
            if f.get("certainty") == "suspect" and finding_key(f) not in judgements]


def _between(text: str, start: str, stop: str) -> str:
    begin = text.find(start)
    if begin < 0:
        return ""
    end = text.find(stop, begin + len(start))
    return text[begin:end if end > 0 else None].strip()


def rules(repo: Path | None = None) -> str:
    """The rules the judge applies, in the documents' own words."""
    from notes_authoring import standard

    parts = [standard.section(ref, repo)["text"] for ref in STANDARD_SECTIONS]
    workbench = (TOOLS / "DATA_CLOSURE_WORKBENCH.md").read_text(encoding="utf-8")
    research = (TOOLS / "DATA_CLOSURE_RESEARCH_Q9_Q10_Q11.md").read_text(encoding="utf-8")
    parts.append(_between(workbench, "- **Q7.", "- **Q9-b"))
    parts.append(_between(workbench, "- **Q9-b", "\n- **Q1"))
    parts.append(_between(research, "### 2.2 ", "### 2.3 "))
    parts.append(_between(research, "### 2.4 ", "\n## 3"))
    return "\n\n".join(p for p in parts if p)


INSTRUCTION = """You judge one finding of a lint over the notes of a software specification.
A note is one line of English prose a code generator receives with the specification;
the generator receives no design document. The rules below say what a note may carry:
a value that code needs is DATA and must live in its home (a declared model, enumeration,
config or data-provider constant, a data-room table) and be named by its address, never
written into the prose. Prose may say what the code does: conditions, algorithm steps,
one member chosen as a condition or a return, a count that is part of the wording.

The lint found a SIGNAL in the note by its form alone. Decide whether, in this note,
the signal is DATA under the rules, or NOT_DATA.
- A reference to a design document, decision, rule number or date (A02 rule 1,
  decision 25, owner 2026-12-07, State 5) is DATA by decision Q7: the generator does not
  receive it; the note must keep the reason and drop the citation.
- A correspondence enumeration member -> value (a string, an integer, a bool, a member of
  another enumeration), or a subset of members defining a category, is DATA (Q9-b/c): its
  home is a record_tuple table. A member given what the code does — a runtime condition,
  a check, a computation, a procedure — is NOT_DATA (F4, F5): SPEC_STANDARD §6.10, "a
  member's function or method is no data"; a table of checks would be a language inside
  the language (owner, 2026-12-08). Members written as values without the enumeration's
  address are still NOT_DATA here (Q9 F5: a remark, not data).
- A number that is the wording (one of, the first, step 2, index 0, argv[1], base cases
  0 and 1 of a recursion, a standard's name such as RFC 8785) is NOT_DATA; a bound,
  limit, size, code, version or any value the code compares against or emits is DATA.
- An English series of ordinary words, or field names in prose, is NOT_DATA; a list of
  values the code must accept, emit or compare is DATA.

- A number or name that stands for a member of a declared set (phase 3 of a declared
  sequence of phases, the members of an enumeration written as words or numerals) is
  DATA: the note must name the member by its address.

- The signal input_by_member asks about a FORM, not a value: a callable takes an
  enumeration and optional inputs, and its notes tie an input to a member. It is DATA when
  a member needs, or alone reads, an input the other members do not: the accepted inputs
  are then a closed list of variants, whose home is one model per kind of input under a
  discriminated_union in State 6 (SPEC_STANDARD 15.2, check 0). It is NOT_DATA when the
  input means the same for every member and the clause only names both.
  Ask this of that signal alone: under any other signal, a note that says which declared
  model the code builds or returns for each member is F4.

The burden of proof is on NOT_DATA. A missed value reaches the generated code as a
guess; a false alarm costs one look. Answer NOT_DATA only when you can say what in the
note's own wording makes the signal wording; when in doubt, answer DATA.

Answer with one JSON object and nothing else:
{"verdict": "data" | "not_data", "form": "<F1..F8, citation, bound, wording, series, ...>",
 "reason": "<one sentence, citing the rule>",
 "home_kind": "<when data: 'table' - a member -> value correspondence or a subset of members that is a category;
   'model' - a form, or a closed set of members no enumeration declares; 'constant' - one value or list the code
   reads; 'config' - a value a deployment changes; 'existing' - it has a home already, the note must name it;
   'drop' - a citation. When not_data: empty>",
 "home": "<when data: what to do, e.g. 'python tools/design_data_room.py <case> create SCHEMA_VALUE_FORM_RULES --row-model ... --key form --total' or 'name = config.x' or 'drop the citation (Q7)'; else empty>"}

=== RULES ===
"""


def prompt(finding: dict[str, Any], note_text: str, spec_context: str) -> str:
    return "\n".join([
        f"NOTE ({finding.get('scope')}, module {finding.get('module')}):",
        note_text,
        "",
        f"FINDING: {finding.get('rule')} {finding.get('code')} — signal {finding.get('signal')}: "
        f"{finding.get('value')!r}",
        f"LINT SAYS: {finding.get('message')}",
        "",
        "SPECIFICATION CONTEXT:",
        spec_context or "(none)",
    ])


_JSON_RE = re.compile(r"\{.*\}", re.S)


def parse(answer: str) -> dict[str, Any]:
    match = _JSON_RE.search(answer or "")
    if not match:
        raise ValueError(f"the judge answered no JSON object: {answer[:200]!r}")
    data = json.loads(match.group(0))
    if data.get("verdict") not in VERDICTS:
        raise ValueError(f"verdict must be one of {sorted(VERDICTS)}: {data.get('verdict')!r}")
    if not isinstance(data.get("reason"), str) or not data["reason"].strip():
        raise ValueError("reason: one sentence")
    kind = str(data.get("home_kind") or "").strip()
    if data["verdict"] == "data" and kind not in HOME_KINDS:
        raise ValueError(f"home_kind must be one of {sorted(HOME_KINDS)}: {kind!r}")
    return {"verdict": data["verdict"], "home_kind": kind if data["verdict"] == "data" else "", "form": str(data.get("form") or ""),
            "reason": data["reason"].strip(), "home": str(data.get("home") or "").strip()}


def judge_one(provider: Any, instruction: str, finding: dict[str, Any], note_text: str,
              spec_context: str) -> dict[str, Any]:
    answer, usage = provider.complete(instruction, prompt(finding, note_text, spec_context))
    verdict = parse(answer)
    return {**verdict, "scope": finding.get("scope"), "rule": finding.get("rule"),
            "signal": finding.get("signal"), "value": finding.get("value"),
            "provider": getattr(provider, "name", type(provider).__name__),
            "judged_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "usage": {k: usage.get(k) for k in ("input_tokens", "output_tokens") if k in usage}}
