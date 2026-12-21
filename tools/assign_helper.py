#!/usr/bin/env python3
"""Teacher helper: read every preferences/<login>.yaml and print a DRAFT of the pairs, tracks and meshes.

    python3 tools/assign_helper.py                          # draft table on stdout (Markdown)
    python3 tools/assign_helper.py --roster logins.txt      # + who has not opened a pull request (one login per line)
    python3 tools/assign_helper.py --out TEAMS-draft.md     # also write the draft to a file, to edit by hand
    python3 tools/assign_helper.py --demo                   # 30 made-up students in a temp folder (to try the helper)
    python3 tools/assign_helper.py --demo --demo-students 31   # odd class: one trio
    python3 tools/assign_helper.py --selftest               # offline checks (pairs, one trio, even / odd class)

Never final: Thibaut edits the draft, then publishes TEAMS.md himself. Rules of the draft:
1. mutual partner wishes (A names B and B names A) are paired first; one-sided wishes are listed, not applied;
2. the other students are paired by their first track wish (same first wish together), in login order;
   an odd number of students = one trio (a domain group, no extra scope): the trio its three members wished
   (each names the two others in partner_wish: [login, login]), else the last student joins a domain-minded pair;
   trio wishes are not kept when the class is even, and only one trio is formed;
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


def wishes(pref):
    """partner_wish = one login (a pair) or a list of the two other logins of a wished trio -> list in lowercase."""
    w = pref.get("partner_wish") or []
    return [str(x).lstrip("@").casefold() for x in (w if isinstance(w, list) else [w])]


def make_pairs(prefs):
    notes, pairs, left = [], [], set(prefs)
    odd = len(prefs) % 2 == 1
    trio = None
    for k in sorted(prefs):                        # a wished trio: each of the three names the two others
        w = wishes(prefs[k])
        if len(w) != 2 or k not in left:
            continue
        group = sorted({k, *w})
        mutual = all(g in prefs and set(wishes(prefs[g])) == set(group) - {g} for g in group)
        if not mutual:
            missing = [g for g in w if g not in prefs]
            notes.append(f"{k} wishes a trio with {' + '.join(w)}: " + (f"{', '.join(missing)} has no preferences file"
                         if missing else "not every member names the two others"))
        elif not odd:
            notes.append(f"trio wish {' + '.join(group)} not kept: even number of students, so pairs only")
        elif trio is not None:
            notes.append(f"trio wish {' + '.join(group)} not kept: only one trio in the class ({' + '.join(trio)} first)")
        else:
            trio = group
            pairs.append(group)
            left -= set(group)
            notes.append(f"odd number of students: trio {' + '.join(group)} as wished (domain track, no extra scope)")
    for k in sorted(prefs):
        w = wishes(prefs[k])
        if len(w) != 1 or k not in left:
            continue
        w = w[0]
        if w in prefs and wishes(prefs[w]) == [k] and w in left:
            pairs.append([k, w])
            left -= {k, w}
        elif w not in prefs:
            notes.append(f"{k} wishes {w}, who has no preferences file")
        elif wishes(prefs[w]) != [k]:
            notes.append(f"{k} wishes {w}, not mutual ({w} wishes {' + '.join(wishes(prefs[w])) or 'nobody'})")
    by_first = sorted(left, key=lambda k: (TRACKS.index(prefs[k]["role_wish"][0]), k))
    while len(by_first) >= 2:
        pairs.append([by_first.pop(0), by_first.pop(0)])
    if by_first:                                   # odd number, no wished trio: the last student joins a domain-minded pair
        cand = [p for p in pairs if len(p) == 2]
        target = min(cand, key=lambda p: sum(rank(prefs[s], "domain") for s in p)) if cand else None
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
        if n % 2 and i >= n - 3:                       # odd class: the last three wish a trio together
            d["partner_wish"] = [x for x in logins[n - 3:] if x != lg]
        d["domain_idea"] = rng.choice(["health access", "energy", "air quality", "school meals", "", "flood risk"]) or None
        if d["domain_idea"] and i % 3 == 0:
            d["domain_idea"] = [d["domain_idea"], "mobility"]        # two ideas
        (t / f"{lg}.yaml").write_text(yaml.safe_dump({k: v for k, v in d.items() if v}), encoding="utf-8")
    return t.parent, logins


def selftest():
    """Offline checks of the draft: pairs only for an even class, exactly one domain trio for an odd one."""
    bad = 0

    def case(name, ok, got=""):
        nonlocal bad
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n      got: {got}"))

    def people(n, **wish):
        out = {}
        for i in range(1, n + 1):
            lg = f"s{i:02d}"
            out[lg] = {"github": lg, "role_wish": [TRACKS[i % 3]]}
        for lg, w in wish.items():
            out[lg]["partner_wish"] = w
        return out

    def groups(prefs):
        pairs, notes = make_pairs(prefs)
        plan = seats(prefs, pairs, 3)
        return pairs, notes, plan

    pairs, notes, plan = groups(people(30))
    case("30 students: 15 pairs, no trio", len(pairs) == 15 and all(len(p) == 2 for p in pairs), pairs)
    pairs, notes, plan = groups(people(31))
    trios = [p for p in pairs if len(p) == 3]
    case("31 students, no trio wish: 15 groups, exactly one trio", len(pairs) == 15 and len(trios) == 1, pairs)
    case("31 students: the trio has the domain track", plan[tuple(trios[0])] == "domain", plan)
    case("31 students: 3 platform + 3 governance pairs, all of two", sorted(len(p) for p, t in plan.items() if t != "domain") == [2] * 6, plan)
    tw = {"s29": ["s30", "s31"], "s30": ["s29", "s31"], "s31": ["s29", "s30"]}
    pairs, notes, plan = groups(people(31, **tw))
    trios = [p for p in pairs if len(p) == 3]
    case("31 students, trio wished by its three members: that trio", trios == [["s29", "s30", "s31"]] and len(pairs) == 15, (pairs, notes))
    case("the wished trio is a domain group", plan[("s29", "s30", "s31")] == "domain", plan)
    tw2 = {"s01": "s02", "s02": "s01", **tw}
    pairs, notes, plan = groups(people(31, **tw2))
    case("a mutual pair wish still gives that pair next to a trio", ["s01", "s02"] in pairs and len([p for p in pairs if len(p) == 3]) == 1, pairs)
    p30 = people(30, s28=["s29", "s30"], s29=["s28", "s30"], s30=["s28", "s29"])
    pairs, notes, plan = groups(p30)
    case("30 students with a trio wish: not kept, 15 pairs, said in a note",
         all(len(p) == 2 for p in pairs) and len(pairs) == 15 and any("even number" in n for n in notes), (pairs, notes))
    p33 = people(33, s01=["s02", "s03"], s02=["s01", "s03"], s03=["s01", "s02"], **tw)
    pairs, notes, plan = groups(p33)
    case("33 students, two trio wishes: one trio only, the other said in a note",
         len([p for p in pairs if len(p) == 3]) == 1 and len(pairs) == 16 and any("only one trio" in n for n in notes), (pairs, notes))
    p31 = people(31, s29=["s30", "s31"], s30=["s29", "s31"], s31=["s29", "s02"])
    pairs, notes, plan = groups(p31)
    case("trio wish not mutual: not formed, said in a note, still one trio for the odd student",
         ["s29", "s30", "s31"] not in pairs and len([p for p in pairs if len(p) == 3]) == 1
         and any("not every member" in n for n in notes), (pairs, notes))
    root, roster = demo(31)
    prefs, skipped = load(root)
    text = draft(prefs, skipped, roster, 3)
    rows = [ln for ln in text.splitlines() if ln.startswith("| domain |") and ln.count(" + ") == 2]
    case("--demo-students 31: files valid, one trio row in a domain table, 15 groups",
         not skipped and len(rows) == 1 and "31 preferences file(s), 15 pair(s)" in text and "student29 + student30 + student31" in rows[0],
         (skipped, rows, text[:300]))
    root, roster = demo(30)
    prefs, skipped = load(root)
    text = draft(prefs, skipped, roster, 3)
    case("--demo (30): no trio row", not skipped and not [ln for ln in text.splitlines() if ln.count(" + ") == 2 and ln.startswith("|")])
    print("ASSIGN SELFTEST OK" if not bad else f"ASSIGN SELFTEST: {bad} case(s) wrong")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--roster", type=Path, help="file of the expected GitHub logins, one per line (# comments allowed)")
    ap.add_argument("--meshes", type=int, default=3)
    ap.add_argument("--out", type=Path, help="also write the draft to this file")
    ap.add_argument("--demo", action="store_true", help="run on made-up students (temp folder)")
    ap.add_argument("--demo-students", type=int, default=30, metavar="N",
                    help="number of made-up students of --demo (31 = odd class, the last three wish a trio)")
    ap.add_argument("--selftest", action="store_true", help="offline checks (pairs, one trio)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    roster = None
    if a.demo:
        a.root, roster = demo(a.demo_students)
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
