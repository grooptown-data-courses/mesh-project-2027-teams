#!/usr/bin/env python3
"""Teacher helper: read every preferences/<login>.yaml and print a DRAFT of the pairs, tracks and meshes.

    python3 tools/assign_helper.py                          # draft table on stdout (Markdown)
    python3 tools/assign_helper.py --roster logins.txt      # + who has not opened a pull request (one login per line)
    python3 tools/assign_helper.py --out TEAMS-draft.md     # also write the draft to a file, to edit by hand
    python3 tools/assign_helper.py --demo                   # 30 made-up students in a temp folder (to try the helper)

Never final: Thibaut edits the draft, then publishes TEAMS.md himself. Rules of the draft:
1. mutual partner wishes (A names B and B names A) are paired first; one-sided wishes are listed, not applied;
2. the other students are paired by their first track wish (same first wish together), in login order;
   an odd number of students = one trio (a domain group, no extra scope);
3. seats: per mesh 1 platform + 1 governance + the rest domain (3 meshes: 3 + 3 + 9 pairs for 15 pairs); a pair's
   score for a track = sum of the rank of that track in both students' role_wish (1 = first wish, 4 = not listed);
   platform seats go first to the best platform scores, ties to pairs that wrote an availability_note;
4. meshes: platform pair i and governance pair i go to mesh i; domain pairs are dealt round-robin.
Reads the files of the repository (run it in an up-to-date clone after merging the green pull requests); invalid
files are skipped and listed (run tools/check_preferences.py first). Needs PyYAML only.
"""
import argparse, random, sys, tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_preferences import TRACKS, check_file  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def load(root):
    prefs, skipped = {}, []
    for p in sorted((root / "preferences").glob("*.yaml")):
        if p.name.startswith("_"):
            continue
        if check_file(p, root):
            skipped.append(p.name)
            continue
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
        d["role_wish"] = [d["role_wish"]] if isinstance(d["role_wish"], str) else d["role_wish"]
        prefs[d["github"].casefold()] = d
    return prefs, skipped


def rank(student, track):
    rw = student.get("role_wish") or []
    return rw.index(track) + 1 if track in rw else 4


def make_pairs(prefs):
    notes, pairs, left = [], [], set(prefs)
    for k in sorted(prefs):
        w = str(prefs[k].get("partner_wish") or "").lstrip("@").casefold()
        if not w or k not in left:
            continue
        if w in prefs and str(prefs[w].get("partner_wish") or "").lstrip("@").casefold() == k and w in left:
            pairs.append([k, w])
            left -= {k, w}
        elif w not in prefs:
            notes.append(f"{k} wishes {w}, who has no preferences file")
        elif str(prefs[w].get("partner_wish") or "").lstrip("@").casefold() != k:
            notes.append(f"{k} wishes {w}, not mutual ({w} wishes {prefs[w].get('partner_wish') or 'nobody'})")
    by_first = sorted(left, key=lambda k: (TRACKS.index(prefs[k]["role_wish"][0]), k))
    while len(by_first) >= 2:
        pairs.append([by_first.pop(0), by_first.pop(0)])
    if by_first:                                   # odd number: the last student joins a domain-minded pair
        target = min(pairs, key=lambda p: sum(rank(prefs[s], "domain") for s in p)) if pairs else None
        if target is None:
            pairs.append(by_first)
        else:
            target.append(by_first[0])
            notes.append(f"odd number of students: {by_first[0]} joins {'+'.join(target[:2])} (trio, domain track)")
    return pairs, notes


def score(prefs, pair, track):
    return sum(rank(prefs[s], track) for s in pair)


def ideas_of(pref):
    """domain_idea = one text or a list of one or two texts (check_preferences.py)."""
    v = pref.get("domain_idea")
    return " / ".join(map(str, v)) if isinstance(v, list) else str(v or "–")


def seats(prefs, pairs, meshes):
    free = [p for p in pairs]
    plan = {}
    for track in ("platform", "governance"):
        cand = sorted((p for p in free if len(p) == 2),
                      key=lambda p: (score(prefs, p, track),
                                     -sum(bool(prefs[s].get("availability_note")) for s in p), p[0]))
        for p in cand[:meshes]:
            plan[tuple(p)] = track
            free.remove(p)
    for p in free:
        plan[tuple(p)] = "domain"
    return plan


def draft(prefs, skipped, roster, meshes):
    pairs, notes = make_pairs(prefs)
    plan = seats(prefs, pairs, meshes)
    letters = "ABCDEFGH"[:meshes]
    mesh_of, k = {}, 0
    for track in ("platform", "governance"):
        for i, p in enumerate([p for p, t in plan.items() if t == track]):
            mesh_of[p] = letters[i % meshes]
    for p in [p for p, t in plan.items() if t == "domain"]:
        counts = {m: sum(1 for q, mm in mesh_of.items() if mm == m) for m in letters}
        mesh_of[p] = min(letters, key=lambda m: (counts[m], m))
        k += 1
    out = ["# TEAMS (DRAFT made by tools/assign_helper.py: Thibaut edits it, it is not final)", "",
           f"{len(prefs)} preferences file(s), {len(pairs)} pair(s), {meshes} meshes.", ""]
    for m in letters:
        out += [f"## Mesh {m}", "", "| Track | Pair (GitHub logins) | Wish rank of this track | Domain ideas |",
                "|---|---|---|---|"]
        for track in TRACKS:
            for p, t in plan.items():
                if t == track and mesh_of[p] == m:
                    ranks = " / ".join(str(rank(prefs[s], track)) for s in p)
                    ideas = " · ".join(ideas_of(prefs[s]) for s in p)
                    out.append(f"| {track} | {' + '.join(prefs[s]['github'] for s in p)} | {ranks} | {ideas} |")
        out.append("")
    unhappy = [f"{prefs[s]['github']} ({t}, not in their wishes)" for p, t in plan.items() for s in p
               if rank(prefs[s], t) == 4]
    out += ["## To check before publishing", ""]
    out += [f"- {n}" for n in notes] or ["- no partner-wish problem"]
    out += [f"- track not wished: {', '.join(unhappy)}"] if unhappy else []
    out += [f"- invalid file skipped: {s}" for s in skipped]
    if roster is not None:
        missing = sorted(r for r in roster if r.casefold() not in prefs)
        extra = sorted(prefs[k]["github"] for k in prefs if k not in {r.casefold() for r in roster})
        out += [f"- no pull request yet: {', '.join(missing)}"] if missing else ["- every student of the roster has a file"]
        out += [f"- not in the roster: {', '.join(extra)}"] if extra else []
    if len(pairs) != 5 * meshes:
        out.append(f"- {len(pairs)} pairs for {meshes} meshes of 5: adjust by hand (a mesh may run with 2 domain pairs)")
    return "\n".join(out) + "\n"


def demo(n=30):
    rng = random.Random(2027)
    t = Path(tempfile.mkdtemp(prefix="assign-demo-")) / "preferences"
    t.mkdir()
    logins = [f"student{i:02d}" for i in range(1, n + 1)]
    for i, lg in enumerate(logins):
        rw = rng.sample(TRACKS, k=rng.randint(1, 3))
        d = {"github": lg, "role_wish": rw}
        if i % 6 == 0 and i + 1 < n:
            d["partner_wish"] = logins[i + 1]
        if i % 6 == 1:
            d["partner_wish"] = logins[i - 1]
        if i % 7 == 3:
            d["partner_wish"] = logins[(i + 4) % n]          # one-sided wish
        if rw[0] == "platform" and i % 2:
            d["availability_note"] = "very available from 22/01 to 05/02"
        d["domain_idea"] = rng.choice(["health access", "energy", "air quality", "school meals", "", "flood risk"]) or None
        if d["domain_idea"] and i % 3 == 0:
            d["domain_idea"] = [d["domain_idea"], "mobility"]        # two ideas
        (t / f"{lg}.yaml").write_text(yaml.safe_dump({k: v for k, v in d.items() if v}), encoding="utf-8")
    return t.parent, logins


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--roster", type=Path, help="file of the expected GitHub logins, one per line (# comments allowed)")
    ap.add_argument("--meshes", type=int, default=3)
    ap.add_argument("--out", type=Path, help="also write the draft to this file")
    ap.add_argument("--demo", action="store_true", help="run on 30 made-up students (temp folder)")
    a = ap.parse_args(argv)
    roster = None
    if a.demo:
        a.root, roster = demo()
        roster = roster[:-1] + ["late-student"]
    elif a.roster:
        roster = [ln.strip().lstrip("@") for ln in a.roster.read_text(encoding="utf-8").splitlines()
                  if ln.strip() and not ln.lstrip().startswith("#")]
    prefs, skipped = load(a.root)
    if not prefs:
        print("no preferences file yet")
        return 0
    text = draft(prefs, skipped, roster, a.meshes)
    print(text, end="")
    if a.out:
        a.out.write_text(text, encoding="utf-8")
        print(f"(draft written to {a.out})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
