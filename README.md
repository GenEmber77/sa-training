# Fifty Days to Solution Architect

A self-hosted learning site for becoming a solution architect on **AWS and Azure** in 50 days: a lesson, a hands-on lab and a quiz every day, ten short video tutorials and eight portfolio projects. Live at **http://sa.ortecplus.com** once installed (see below).

- **50 daily lessons** in 10 modules, each topic shown on AWS and Azure side by side, with CLI labs set in Sydney (`ap-southeast-2` / `australiaeast`).
- **150 quiz questions** with explanations, aligned to SAA-C03, AZ-104 and AZ-305 (exam outlines checked November 2026).
- **10 video tutorials** (1–1.5 minutes each, on-screen captions, no voice-over), rendered from code in `tools/videos.py`.
- **8 practice projects**, from a static site on both clouds to a multi-cloud capstone design package.
- **Practice exams:** a full-length SAA-C03 mock (65 questions, 130 minutes), AZ-104 and AZ-305 mocks (40 questions each, AZ-305 with a case study) and a 30-question quick quiz drawn from the daily lessons. Exam mode is timed with results by domain; practice mode shows each answer as you go.
- **AWS ↔ Azure service map** with 140 rows, an exams page, and progress tracking that stays in your browser (back it up from the footer to move between phone and laptop).

## Put it on your Lightsail server

The site runs on the same Lightsail server as Meme Radar. It adds its own Caddy site block and never touches Meme Radar's.

1. **DNS:** at your DNS provider, add an **A record** for `sa` (so `sa.ortecplus.com`) pointing at the server's static IP, the same IP that `gg.ortecplus.com` uses. Check it with `ping sa.ortecplus.com`.
2. **Install:** open the Lightsail console, click **Connect using SSH** on the instance, and paste:
   ```bash
   curl -fsSL https://raw.githubusercontent.com/GenEmber77/sa-training/main/deploy/install.sh -o sa-install.sh
   sudo bash sa-install.sh sa.ortecplus.com
   ```
3. Open **http://sa.ortecplus.com**.

That's it. **Auto-deploy** is on: the server checks GitHub every 2 minutes and goes live with whatever is on `main`. To update by hand: `sudo bash /opt/sa-training/deploy/update.sh`.

### HTTPS (recommended)

1. In Lightsail → instance → **Networking**, add **HTTPS (443)** to the IPv4 firewall.
2. Run: `sudo SA_HTTPS=1 bash /opt/sa-training/deploy/install.sh sa.ortecplus.com`

Caddy gets and renews a free Let's Encrypt certificate for `sa.ortecplus.com` only. Meme Radar stays as it is.

### Without GitHub (deployment package)

Copy `sa-training-deploy-<version>.tar.gz` to the server (Lightsail's browser SSH has an upload button, or use `scp`), then:

```bash
tar xzf sa-training-deploy-*.tar.gz
sudo bash sa-training/deploy/install.sh sa.ortecplus.com
```

Package installs don't auto-deploy; install a newer package the same way to update. Build a package with `bash tools/package.sh`.

### What the installer changes on the server

| Path | What |
|---|---|
| `/opt/sa-training` | A shallow git checkout of this repo; Caddy serves `/opt/sa-training/site` |
| `/etc/caddy/sites.d/sa-training.caddy` | This site's Caddy block, generated from `deploy/Caddyfile.site` |
| `/etc/caddy/Caddyfile` | One line appended: `import /etc/caddy/sites.d/*.caddy` |
| `/etc/systemd/system/sa-training-update.{service,timer}` | Auto-deploy every 2 minutes |

Every Caddy change is validated first. If validation fails, the previous config is put back and Caddy isn't reloaded, so Meme Radar keeps running. Meme Radar's own `install.sh` rewrites `/etc/caddy/Caddyfile`; if you ever re-run it, this site's updater puts the import line back within 2 minutes (or run `update.sh` straight away).

Logs: `sudo journalctl -u sa-training-update -n 20` and `sudo journalctl -u caddy -n 50`.

## Repository layout

```
content/
  site.yaml            modules, colours, exams
  days/m01-…m10-….md   the 50 lessons (5 per file, each with front matter)
  projects/projects.md the 8 practice projects
  cheatsheet.yaml      AWS ↔ Azure service map
  exams/*.md           practice exams (one file per exam)
assets/                CSS, JavaScript, favicon (copied into site/assets)
tools/
  build.py             builds site/ from content/
  videos.py            video scripts (scenes, diagrams, captions)
  render_videos.py     renders site/videos/*.mp4 with Pillow + ffmpeg
  check_links.py       internal link checker
  package.sh           builds the deployment tarball
deploy/                install.sh, update.sh, Caddy template, systemd units
tests/deploy-test.sh   end-to-end test of the deploy scripts in a sandbox
site/                  the built website (committed, so the server needs no build tools)
```

## Editing content

Lessons are Markdown. Each day starts with front matter:

```yaml
---
day: 12
title: Network security - security groups, NACLs, NSGs and firewalls
summary: One sentence shown under the title.
time: 2 h
aws: [Security groups, Network ACLs]
azure: [NSGs, Azure Firewall]
project: p3          # optional link to a practice project
exams: [SAA-C03, AZ-305]
---
```

Quizzes are fenced blocks:

````markdown
```quiz
? Question text
- Wrong option
* Correct option
- Wrong option
> Explanation shown after answering.
```
````

Practice exams use the same markers, plus `@domain` lines and case studies. Stems that say "(Choose two.)" must have exactly two `*` answers; the build checks this:

````markdown
@secure
? A question stem. (Choose two.)
* Correct option
* Correct option
- Wrong option
- Wrong option
> Explanation.

:: case Company name
Case study text in Markdown.
::
@data
? Questions here belong to the case study...
:: endcase
````

Then rebuild and check:

```bash
pip install markdown-it-py pyyaml    # once
python3 tools/build.py
python3 tools/check_links.py
```

Commit both `content/` and `site/`. After a push to `main`, the server picks it up within 2 minutes.

### Videos

Video scripts live in `tools/videos.py`. To re-render (needs Pillow and ffmpeg, about a minute and a half for all ten on two cores):

```bash
python3 tools/render_videos.py --stills          # review PNG stills first, in build-stills/
python3 tools/render_videos.py --only v03        # one video
python3 tools/render_videos.py                   # all
python3 tools/build.py                           # embed durations and transcripts
```

## Tests

```bash
bash tests/deploy-test.sh      # 22 checks: install, idempotency, Caddyfile repair, updates, bad-config rollback, HTTPS, package mode
python3 tools/check_links.py
```

## Credits

Fira Sans by Carrois Apostrophe and Mozilla, under the SIL Open Font License (`site/assets/fonts/OFL-FiraSans.txt`). AWS and Azure service names belong to their owners; this is an independent study guide.
