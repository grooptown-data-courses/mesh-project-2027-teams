#!/usr/bin/env python3
"""Check the preferences files of the Data Mesh project teams repository (the CI of every pull request).

    python3 tools/check_preferences.py                         # every file of preferences/ (also run on main)
    python3 tools/check_preferences.py --author LOGIN --base SHA --head SHA
                                                               # + pull-request rules on `git diff --name-status BASE...HEAD`
    python3 tools/check_preferences.py --selftest              # good / bad fixtures of tools/selftest_fixtures/

Pull-request rules: the PR touches only preferences/<author>.yaml (author = github.event.pull_request.user.login),
one file per PR. Logins listed in .github/teachers.txt (one per line) skip the pull-request rules (teacher PRs).
File rules: YAML mapping with only the known fields; `github` = file name = a GitHub login; `role_wish` = 1 to 3 of
platform | governance | domain, no repeat; optional `first_name` (first name only), `partner_wish` (another login, or a list of the 2 other
logins of a wished trio),
`domain_idea` (one text or a list of 1 to 2 texts, <= 200 chars each), `availability_note` (<= 200), `comment` (<= 300); no e-mail address or phone number
anywhere (public repository). Needs PyYAML only. Exit 0 = OK, 1 = errors (one line each), 2 = bad usage.
"""
import argparse, re, subprocess, sys, tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FIX = Path(__file__).resolve().parent / "selftest_fixtures"
PREFS = "preferences"
LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")   # GitHub login rules
FIRST = re.compile(r"^[^\W\d_][^\W\d_'’ -]*(?:['’ -][^\W\d_]+)?$")           # one first name, or two joined (Jean-Luc, Anne Marie)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?\d[\s.-]?){9,}")
TRACKS = ("platform", "governance", "domain")
MAXLEN = {"availability_note": 200, "comment": 300}
MAX_IDEAS, IDEA_LEN = 2, 200
MAX_PARTNERS = 2                     # 1 login = a pair; 2 logins = a trio (only when the class is odd)
FIELDS = ("github", "first_name", "partner_wish", "role_wish", "domain_idea", "availability_note", "comment")


def teachers(root):
    f = root / ".github" / "teachers.txt"
    if not f.is_file():
        return set()
    return {ln.strip().lstrip("@").casefold() for ln in f.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")}


def check_file(path, root):
    """Errors of one preferences file (path inside root/preferences)."""
    rel = path.relative_to(root).as_posix()
    errs = []
    if path.suffix != ".yaml":
        return [f"{rel}: only <github-login>.yaml files go in {PREFS}/"]
    if path.stat().st_size > 2048:
        return [f"{rel}: file too long (2 KB max)"]
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        return [f"{rel}: not valid YAML: {str(e).splitlines()[0]}"]
    if not isinstance(doc, dict):
        return [f"{rel}: must be a YAML mapping (key: value lines), copy {PREFS}/_example.yaml"]
    for k in doc:
        if k not in FIELDS:
            errs.append(f"{rel}: unknown field {k!r} (allowed: {', '.join(FIELDS)}); no e-mail, surname or phone here")
    gh = doc.get("github")
    if not isinstance(gh, str) or not LOGIN.match(gh):
        errs.append(f"{rel}: github must be your GitHub login (letters, digits, single hyphens, 39 chars max)")
    elif not path.name.startswith("_") and gh.casefold() != path.stem.casefold():
        errs.append(f"{rel}: github is {gh!r} but the file is named {path.name}: name it {PREFS}/{gh}.yaml")
    fn = doc.get("first_name")
    if fn is not None and (not isinstance(fn, str) or len(fn) > 30 or not FIRST.match(fn.strip())):
        errs.append(f"{rel}: first_name = your first name only (letters, 30 chars max), or leave the line out")
    pw = doc.get("partner_wish")
    if pw is not None:
        wishes = pw if isinstance(pw, list) else [pw]
        if not 1 <= len(wishes) <= MAX_PARTNERS or not all(isinstance(w, str) and LOGIN.match(w.lstrip("@")) for w in wishes):
            errs.append(f"{rel}: partner_wish must be the GitHub login of your partner (or a list of the two logins of "
                        "a trio you want to form), or leave the line out")
        elif isinstance(gh, str) and any(w.lstrip("@").casefold() == gh.casefold() for w in wishes):
            errs.append(f"{rel}: partner_wish cannot be yourself")
        elif len({w.lstrip("@").casefold() for w in wishes}) != len(wishes):
            errs.append(f"{rel}: partner_wish lists the same login twice")
    rw = doc.get("role_wish")
    if isinstance(rw, str):
        rw = [rw]
        errs.append(f"{rel}: role_wish must be a list, e.g. [domain] or [platform, domain, governance]")
    if not isinstance(rw, list) or not 1 <= len(rw) <= 3:
        errs.append(f"{rel}: role_wish must list 1 to 3 tracks, most wanted first: {', '.join(TRACKS)}")
    else:
        bad = [r for r in rw if r not in TRACKS]
        if bad:
            errs.append(f"{rel}: role_wish {bad} unknown: use only {', '.join(TRACKS)} (lowercase)")
        if len(set(map(str, rw))) != len(rw):
            errs.append(f"{rel}: role_wish lists a track twice")
    for k, n in MAXLEN.items():
        v = doc.get(k)
        if v is not None and (not isinstance(v, str) or len(v) > n):
            errs.append(f"{rel}: {k} must be one text of {n} characters max")
    di = doc.get("domain_idea")
    if di is not None:
        ideas = di if isinstance(di, list) else [di]
        if not 1 <= len(ideas) <= MAX_IDEAS or not all(isinstance(i, str) and i.strip() and len(i) <= IDEA_LEN for i in ideas):
            errs.append(f"{rel}: domain_idea must be one or two ideas, each one text of {IDEA_LEN} characters max "
                        "(write each idea on its own '- ' line, without ': ' inside)")
    for k, v in doc.items():
        text = " | ".join(map(str, v)) if isinstance(v, list) else v
        if isinstance(text, str) and (EMAIL.search(text) or PHONE.search(text)):
            errs.append(f"{rel}: {k} looks like an e-mail address or a phone number: remove it (public repository)")
    return errs


def check_all(root):
    d = root / PREFS
    errs, n = [], 0
    if not d.is_dir():
        return [f"{PREFS}/ folder missing"], 0
    for p in sorted(d.iterdir()):
        if p.is_dir():
            errs.append(f"{p.relative_to(root).as_posix()}: no sub-folder in {PREFS}/")
            continue
        if p.name in ("README.md", ".gitkeep"):
            continue
        errs += check_file(p, root)
        n += not p.name.startswith("_")
    return errs, n


def pr_rules(author, changes, root):
    """changes = list of (status letter, path) from git diff --name-status. Errors of the pull-request rules."""
    if author.casefold() in teachers(root):
        return []
    want = f"{PREFS}/{author}.yaml"
    errs = []
    if not changes:
        errs.append("the pull request changes no file")
    for status, path in changes:
        if path.casefold() != want.casefold():
            errs.append(f"{path}: this pull request may only add or edit {want} (your own file; "
                        f"author of the pull request = {author})")
    if len(changes) > 1:
        errs.append(f"one file per pull request: this one changes {len(changes)} files")
    return errs


def git_changes(base, head, root):
    out = subprocess.run(["git", "diff", "--name-status", "--no-renames", f"{base}...{head}"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    return [(ln.split("\t", 1)[0][:1], ln.split("\t", 1)[1]) for ln in out.splitlines() if "\t" in ln]


def run(root, author=None, changes=None):
    errs, n = check_all(root)
    if author is not None:
        errs = pr_rules(author, changes or [], root) + errs
    return errs, n


def selftest():
    """Each fixture of selftest_fixtures/{good,bad}/ is checked alone in a temp repo as preferences/<github>.yaml
    (bad fixtures: first line '# expect: <text>' = a fragment of the expected error), then the pull-request rules."""
    bad_cases = 0

    def case(name, ok):
        nonlocal bad_cases
        bad_cases += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")

    def repo(files, teacher=None):
        t = Path(tempfile.mkdtemp(prefix="prefs-selftest-"))
        (t / PREFS).mkdir()
        (t / ".github").mkdir()
        if teacher:
            (t / ".github" / "teachers.txt").write_text(f"# teacher logins\n{teacher}\n", encoding="utf-8")
        for name, text in files.items():
            (t / PREFS / name).write_text(text, encoding="utf-8")
        return t

    case("the example file of the repository is valid", not check_file(ROOT / PREFS / "_example.yaml", ROOT))
    errs, _ = check_all(ROOT)
    case("the preferences/ folder of the repository is valid", not errs)
    for f in sorted((FIX / "good").glob("*.yaml")):
        text = f.read_text(encoding="utf-8")
        gh = yaml.safe_load(text)["github"]
        errs, n = run(repo({f"{gh}.yaml": text}))
        case(f"good/{f.name}: accepted", not errs and n == 1)
        if errs:
            print("   ", *errs, sep="\n    ")
    for f in sorted((FIX / "bad").glob("*.yaml")):
        text = f.read_text(encoding="utf-8")
        expect = text.splitlines()[0].split("# expect:", 1)[1].strip()
        name = text.splitlines()[1].split("# file:", 1)[1].strip() if "# file:" in text.splitlines()[1] else "ada-l.yaml"
        errs, _ = run(repo({name: text}))
        ok = any(expect in e for e in errs)
        case(f"bad/{f.name}: refused with '{expect}'", ok)
        if not ok:
            print("    got:", errs)
    good = (FIX / "good" / "full.yaml").read_text(encoding="utf-8")
    t = repo({"ada-l.yaml": good})
    pr = [
        ("PR adding the author's own file", "ada-l", [("A", "preferences/ada-l.yaml")], None),
        ("PR editing the author's own file (login case differs)", "Ada-L", [("M", "preferences/ada-l.yaml")], None),
        ("PR adding another student's file", "grace-h", [("A", "preferences/ada-l.yaml")], "may only add or edit"),
        ("PR touching a file outside preferences/", "ada-l", [("A", "preferences/ada-l.yaml"), ("M", "README.md")],
         "one file per pull request"),
        ("PR changing the CI", "ada-l", [("M", ".github/workflows/preferences.yml")], "may only add or edit"),
        ("PR with no file", "ada-l", [], "changes no file"),
    ]
    for name, author, changes, expect in pr:
        errs, _ = run(t, author, changes)
        ok = (not errs) if expect is None else any(expect in e for e in errs)
        case(f"{name}: {'accepted' if expect is None else 'refused'}", ok)
        if not ok:
            print("    got:", errs)
    tt = repo({"ada-l.yaml": good}, teacher="teacher-login")
    errs, _ = run(tt, "teacher-login", [("A", "TEAMS.md"), ("M", "README.md")])
    case("teacher PR (login in .github/teachers.txt) touching TEAMS.md: accepted", not errs)
    errs, _ = run(repo({"notes.txt": "hello"}))
    case("a non-YAML file in preferences/: refused", any("only <github-login>.yaml" in e for e in errs))
    print("SELFTEST OK" if not bad_cases else f"SELFTEST: {bad_cases} case(s) wrong")
    return 1 if bad_cases else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--author", help="GitHub login of the pull-request author (turns on the pull-request rules)")
    ap.add_argument("--base", help="base commit of the pull request")
    ap.add_argument("--head", help="head commit of the pull request")
    ap.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this repository)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    changes = None
    if a.author:
        if not (a.base and a.head):
            ap.error("--author needs --base and --head")
        changes = git_changes(a.base, a.head, a.root)
    errs, n = run(a.root, a.author, changes)
    for e in errs:
        print(f"ERROR {e}")
    if errs:
        print(f"{len(errs)} error(s): fix them and push again (format: {PREFS}/_example.yaml)")
        return 1
    print(f"OK: {n} preferences file(s)" + (f", pull request of {a.author} follows the rules" if a.author else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
