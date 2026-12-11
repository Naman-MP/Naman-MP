# GitHub Profile Setup & Polish Guide (`Naman-MP/Naman-MP`)

This guide walks through deploying your new 8-bit Arcade × ROS 2 GitHub Profile README, linking individual project repositories as you publish them, managing the optional daily telemetry workflow, and polishing your GitHub sidebar and pinned repositories.

---

## 1. Deploy to `github.com/Naman-MP/Naman-MP`

GitHub displays a profile README whenever you have a **public** repository whose name matches your username (`Naman-MP/Naman-MP`) with a `README.md` at the root.

### Option A — Using GitHub CLI (`gh`)

```bash
cd Naman-MP
git init -b main
git add .
git commit -m "feat: launch 8-bit arcade x ROS 2 profile README"
gh repo create Naman-MP/Naman-MP --public --source=. --remote=origin --push
```

### Option B — Using Git + GitHub Web UI

1. Go to [github.com/new](https://github.com/new).
2. Set **Repository name** to `Naman-MP` (exact casing — GitHub will display the *"You found a secret! Naman-MP/Naman-MP is a special repository"* banner).
3. Choose **Public** and leave *"Add a README file"* unchecked so there are no merge conflicts.
4. Push this folder:

```bash
cd Naman-MP
git init -b main
git add .
git commit -m "feat: launch 8-bit arcade x ROS 2 profile README"
git remote add origin https://github.com/Naman-MP/Naman-MP.git
git push -u origin main
```

---

## 2. Link Individual Project Repos (Zero 404s Out of the Box)

All 6 quest cards currently link safely to `https://github.com/Naman-MP?tab=repositories` so visitors never hit a dead link while repos are private or in active development.

Whenever you publish a project repo (or live demo), replace its `href="https://github.com/Naman-MP?tab=repositories"` in `README.md` at the exact lines below:

| Card | Project | `README.md` Location | Replacement Target Example |
| :--- | :--- | :--- | :--- |
| `card-01-business` | **Business-Builder Agent** *(Active Sprint)* | **Line 33** (1st `<a>`) | `https://github.com/Naman-MP/<business-agent-repo>` |
| `card-02-memory` | **Self-Improving Memory Agent** | **Line 33** (2nd `<a>`) | `https://github.com/Naman-MP/<memory-agent-repo>` |
| `card-03-research` | **Autonomous Research Agent** | **Line 36** (1st `<a>`) | `https://github.com/Naman-MP/<research-agent-repo>` |
| `card-04-invento` | **Invento Voice** | **Line 36** (2nd `<a>`) | `https://github.com/Naman-MP/<invento-voice-repo>` |
| `card-05-robotics` | **Robotics & Embedded Lab** | **Line 39** (1st `<a>`) | `https://github.com/Naman-MP/<robotics-lab-repo>` |
| `card-06-rag` | **Retrieval-Augmented Systems** | **Line 39** (2nd `<a>`) | `https://github.com/Naman-MP/<rag-systems-repo>` |

> **Tip:** Private or work-in-progress builds can stay pointed at `https://github.com/Naman-MP?tab=repositories` (or a demo video / Devpost URL) until their repositories go public.

---

## 3. Optional Live Telemetry Workflow (GitHub Actions)

Your telemetry strip (`assets/arcade-stats-dark.svg` & `assets/arcade-stats-light.svg`) works **100% statically out of the box** and can also auto-update daily with live GitHub GraphQL metrics (`PUBLIC REPOS`, `COMMITS (YR)`, `TOTAL STARS`, while preserving `TIME ESTIMATE: 2H -> INF`).

### How It Works
- **Workflow**: `.github/workflows/update-profile.yml`
- **Generator**: `scripts/update_arcade_stats.py`
- **Schedule**: Runs daily at `06:00 UTC` (`11:30 IST`) + on-demand via **Actions → Update Arcade Telemetry → Run workflow**.
- **Auth**: Uses the built-in `GITHUB_TOKEN` (no Personal Access Token needed for public profile stats).
- **Clean Git History**: Commits as `github-actions[bot]` **only** when the generated SVG files actually change (`git diff --cached --quiet`), and prints zero fragile timestamps — so your personal contribution graph is never inflated by bot commits.

### One-Time Check to Enable Auto-Updates
1. In your `Naman-MP/Naman-MP` repository on GitHub, open **Settings → Actions → General**.
2. Under **Workflow permissions**, select **Read and write permissions** and click **Save**.
3. Open the **Actions** tab → **Update Arcade Telemetry** → click **Run workflow** to trigger your first live sync immediately.

### Good to Know
- **60-day inactivity pause**: GitHub automatically pauses scheduled cron workflows on public repos with no commits for 60 days. Because the SVGs omit timestamps, your profile never looks stale; click **Run workflow** anytime to resume.
- **Prefer 100% static SVGs?** Either disable the workflow under **Actions → Update Arcade Telemetry → ⋯ → Disable workflow**, or delete `.github/workflows/update-profile.yml`.
- **Regenerate locally (offline)**:
  ```bash
  python3 scripts/update_arcade_stats.py --static
  ```

---

## 4. GitHub Sidebar & Pinned Repos Polish Checklist

Right underneath your Profile README, visitors immediately see your **left sidebar** and **Pinned Repositories**. Polishing both takes ~3 minutes and multiplies the impact of the new README:

- [ ] **Profile Sidebar** ([github.com/settings/profile](https://github.com/settings/profile))
  - **Name**: `Naman MP`
  - **Bio**: `B.Tech CS (Applied AI) '30 @ Polaris · Building AI Agents, ROS 2 Robotics & Backend Systems`
  - **Company**: `Polaris School of Technology`
  - **Location**: `Bengaluru, India`
  - **Social Accounts**:
    - LinkedIn: `https://www.linkedin.com/in/naman-mp-b2980a361/`
    - Instagram: `https://www.instagram.com/_namanmp.__/`
  - **Public Email**: `namanmp069@gmail.com` *(optional — already linked in the README)*
- [ ] **Re-Pin Flagship Repositories**
  - Click **Customize your pins** on `https://github.com/Naman-MP`.
  - Unpin early starter repos (`simon-game`, `study_performance_by_students_ml_regression`) as soon as your flagship AI Agent / Voice AI / ROS 2 repos are public so your pinned section matches the engineering depth of the README.
  - Add a crisp 1-sentence description and 3–5 GitHub topics (e.g., `langgraph`, `ai-agents`, `ros2`, `esp32`, `fastapi`) to every pinned repository.
- [ ] **Fix Description Typo on `building-microguard`**
  - Open [`Naman-MP/building-microguard`](https://github.com/Naman-MP/building-microguard) → click the **⚙️ gear icon** next to **About**.
  - Update `"built a small deep learning library called microgram"` → `"Micrograd-style scalar autograd and neural network engine built from scratch in Python"`.

---

## 5. Regenerating or Updating Profile Assets Later

All SVGs in `./assets/` are generated deterministically by Python scripts in `./scripts/` with zero third-party dependencies:

| Script | Generated SVGs (`-dark.svg` + `-light.svg`) | When to Re-run |
| :--- | :--- | :--- |
| `scripts/build_hero_and_footer.py` | `hero-arcade`, `console-card`, `runtime-footer` | Updating your active quest, role, or degree details |
| `scripts/build_systems_svgs.py` | `schematic-bench`, `card-01-business` .. `card-06-rag` | Rotating featured projects or hardware/stack layers |
| `scripts/update_arcade_stats.py` | `arcade-stats` | Updating static telemetry defaults or active sprint name |
