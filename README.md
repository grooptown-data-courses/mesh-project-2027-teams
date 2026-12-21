# Data Mesh project 2027: your team preferences

Telecom Paris, Data Mesh project (January–February 2027). This public repository collects **one preferences file per
student**. Thibaut then forms the 15 pairs, gives each pair its track (platform, governance or domain) and its mesh
(A, B or C), and publishes the result here, in `TEAMS.md`, **before Fri 22/01**. The M0 workshop of 22/01 starts with
known pairs.

## Before 22/01: have one or two domains in mind

**Every student**, whatever the tracks you ask for, finds **one or two data domains** they would like to work on, **each
with one open source and its licence**. You may get a domain seat even if you asked for another track, and a mesh with no
domain idea loses its workshop on 22/01. Not graded, not binding: you may still change your mind after you send your file.

- **Domain:** open data with real public value (health access, energy, mobility, climate…); no personal data; at most
  1 GB raw, or a time window or a region of it.
- **Source and licence:** one page you opened, where you can read the licence (for example on https://www.data.gouv.fr).

## What to do (5 minutes, before Sun 17/01, 23:59)

Open **one pull request** that adds **one file**: `preferences/<your-github-login>.yaml`.

1. Copy the example below (or `preferences/_example.yaml`) and fill it in. Only `github` and `role_wish` are required.
2. Name the file exactly like your GitHub login, for example `preferences/ada-l.yaml` for the login `ada-l`.
3. Open the pull request. A check runs on it: green = done. Red = read the message, fix your file, push again.

```yaml
github: ada-l                       # your GitHub login = the file name (required)
first_name: Ada                     # optional, first name only
partner_wish: grace-h               # optional: the GitHub login of the partner you want (they name you too)
role_wish: [platform, domain, governance]   # required: 1 to 3 of platform | governance | domain, most wanted first
domain_idea:                        # one or two ideas, each with one open source and its licence (200 characters max each)
  - access to GPs per commune (APL index of the DREES, data.gouv.fr, Licence Ouverte 2.0)
  - regional electricity consumption (RTE éCO2mix, Licence Ouverte 2.0)
availability_note: very available from 22/01 to 05/02   # optional; say it if you want the platform track
comment: happy to work with anyone                       # optional, 300 characters max
```

**Partner:** you get the partner you want when you **both** name each other in `partner_wish`. Otherwise Thibaut forms
the pair. **Trio:** with an odd number of students, one domain group is a trio (same scope as a pair, project brief
§3). To ask to be that trio together, each of the three writes the two other logins as a list,
`partner_wish: [grace-h, alan-t]`; it is kept only if the class is odd, all three name the two others, and no other
trio was formed first; otherwise you are paired. **Tracks:** each mesh has 1 platform pair, 1 governance pair and 3 domain pairs; the platform pair must deliver
first, so ask for it only if you are both very available from 22/01 to 05/02. **Domain ideas:** one or two, one
per `- ` line; a single line of text (`domain_idea: …`) is accepted too.

**Platform track and the mesh VM:** Telecom Paris lends one Linux virtual machine per mesh, and the platform pair runs
it (project brief §4.5). It is reachable only from the school network or through the **Telecom Paris VPN**, its web
pages use a self-signed certificate, and you log in by SSH with a key. If you get the platform
track and your mesh wants its VM, your pair sends its two **public** keys in one e-mail (brief §4.5), never in this
repository. The VM is optional, and no milestone needs it.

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
- `github` = your login = the file name; `partner_wish` is another valid GitHub login, or a list of the two other
  logins of a wished trio (never your own);
- `role_wish` = 1 to 3 of `platform`, `governance`, `domain`, each at most once;
- `domain_idea` = one or two ideas, each 200 characters max;
- only the fields above; no e-mail address, no phone number, no surname.

## Privacy
This repository is **public**: anyone can read your file. Write your GitHub login and, if you like, your first name;
**never your e-mail, surname, phone or student number.** The Google account you will use for BigQuery is collected
**privately, by e-mail, never here**: by the same deadline, **Sun 17/01, 23:59**, each student sends it to Thibaut (his
address is in the project brief), subject `[Mesh project] Google account`, with one line:
`<github-login>, <the Google account you will log in with>`. Never put it in your preferences file, a commit, an issue or a pull request.
**No Gmail?** Use your school address as a Google account: on https://accounts.google.com/signup choose *Create account → For my personal use*, then **Use your existing email or phone number** (not a new Gmail address), type your `@telecom-paris.fr` address and enter the code Google e-mails to it ([Google help](https://support.google.com/accounts/answer/27441)); a personal Gmail works too.

## After the deadline
- **No pull request by Sun 17/01, 23:59?** Thibaut still places you, where a seat is left.
- **Before Fri 22/01:** `TEAMS.md` lists the pairs (two GitHub logins; three for the trio of an odd class), their
  track and their mesh. Your pair chooses
  its pair id (`a_<slug>`, `b_<slug>` or `c_<slug>`) on 22/01, in its charter pull request in the mesh registry.
- A question? First the project brief and the FAQ; a private matter: by e-mail to Thibaut, not in an issue here.

## Teacher files (not for students)
`tools/check_preferences.py` (the CI check, `--selftest`), `tools/assign_helper.py` (draft of the teams for the teacher,
never final; one trio for an odd class; `--demo --demo-students 31`, `--selftest`), `.github/workflows/preferences.yml` (the CI).
