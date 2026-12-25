"""Haiku перечисляет все подходящие этапы; старшинство применяет код (max). О правиле модель не знает."""
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
for b in (1, 2):
    s = (X/f"prompts/rendered/c{b}.md").read_text()
    def sub(a, c):
        global s; assert s.count(a) == 1, a; s = s.replace(a, c)
    sub("Decide which design state OWNS the decision the statement expresses or asks about.", "Decide which design states, by the boundaries below, may own the decision the statement expresses or asks about.")
    sub('owning_state, one of: 0, 1, 2, 3, 4, 5, 6, 7 (numbers), "ambiguous" (two states own it equally), "outside_method"', 'fits: a list of every state 0-7 whose "Owns" line covers the content of the statement itself. Most statements fit exactly one state. List a second one only when its "Owns" line really covers the same content, not because it would later build on it or enforce it. Instead of states the list may hold one of: "outside_method"')
    sub('"owning_state": 2, "kind"', '"fits": [2], "kind"')
    (H/f"inputs/f{b}.md").write_text(s)
