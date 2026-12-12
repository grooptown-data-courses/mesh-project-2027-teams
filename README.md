# Data Mesh project 2027: your team preferences

Telecom Paris, Data Mesh project (January–February 2027). This public repository collects **one preferences file per
student**. Thibaut then forms the 15 pairs, gives each pair its track (platform, governance or domain) and its mesh
(A, B or C), and publishes the result here, in `TEAMS.md`, **before Fri 22/01**. The M0 workshop of 22/01 starts with
known pairs.

## What to do (5 minutes, before Sun 17/01, 23:59)

Open **one pull request** that adds **one file**: `preferences/<your-github-login>.yaml`.

1. Copy the example below (or `preferences/_example.yaml`) and fill it in. Only `github` and `role_wish` are required.
2. Name the file exactly like your GitHub login, for example `preferences/ada-l.yaml` for the login `ada-l`.
3. Open the pull request. A check runs on it: green = done. Red = read the message, fix your file, push again.

```yaml
github: ada-l                       # your GitHub login = the file name (required)
first_name: Ada                     # optional, first name only
partner_wish: grace-h               # optional: the GitHub login of the partner you want (they name you too)
role_wish: [platform, domain, governance]   # required: your tracks, in order of preference
domain_idea: access to GP surgeries per district, from the national health open data   # optional, 200 characters max
availability_note: very available from 22/01 to 05/02   # optional; say it if you want the platform track
comment: happy to work with anyone                       # optional, 300 characters max
```

**Partner:** you get the partner you want when you **both** name each other in `partner_wish`. Otherwise Thibaut forms
the pair. **Tracks:** each mesh has 1 platform pair, 1 governance pair and 3 domain pairs; the platform pair must deliver
first, so ask for it only if you are both very available from 22/01 to 05/02. **Domain idea:** open data with real public
value (health access, energy, mobility, climate…); no personal data. The idea is not binding.

### With the GitHub website (no git needed)
In this repository: **Add file → Create new file**, type `preferences/<your-login>.yaml`, paste and fill the example,
then **Propose changes → Create pull request**. GitHub makes the fork for you.

### With git
```bash
gh repo fork grooptown-data-courses/mesh-project-2027-teams --clone && cd mesh-project-2027-teams
cp preferences/_example.yaml preferences/<your-login>.yaml        # then edit it
python3 -m pip install pyyaml && python3 tools/check_preferences.py   # optional: the same check as the CI
git switch -c prefs-<your-login> && git add preferences/<your-login>.yaml
git commit -m "Preferences of <your-login>" && git push -u origin prefs-<your-login>
gh pr create --fill
```

To change your wishes before the deadline: push a new commit to your pull request, or open a new one that edits only
your own file.

## The rules the check applies
- the pull request touches **only** `preferences/<your-login>.yaml` (your login = the author of the pull request);
- `github` = your login = the file name; `partner_wish` is another valid GitHub login;
- `role_wish` = 1 to 3 of `platform`, `governance`, `domain`, each at most once;
- only the fields above; no e-mail address, no phone number, no surname.

## Privacy
This repository is **public**: anyone can read your file. Write your GitHub login and, if you like, your first name;
**never your e-mail, surname, phone or student number.** The Google account you will use for BigQuery is collected
**privately, later**: once `TEAMS.md` is published, each student sends it by e-mail to Thibaut (his address is in the
project brief), subject `[Mesh project] Google account`, by **Sun 24/01, 23:59**.

## After the deadline
- **No pull request by Sun 17/01, 23:59?** Thibaut still places you, where a seat is left.
- **Before Fri 22/01:** `TEAMS.md` lists the pairs (two GitHub logins), their track and their mesh. Your pair chooses
  its pair id (`a_<slug>`, `b_<slug>` or `c_<slug>`) on 22/01, in its charter pull request in the mesh registry.
- A question? Ask it by e-mail to Thibaut, not in an issue here.

## Teacher files (not for students)
`tools/check_preferences.py` (the CI check, `--selftest`), `tools/assign_helper.py` (draft of the teams for the teacher,
never final), `.github/workflows/preferences.yml` (the CI).
