---
name: github-project-to-story
description: >-
  Convert a GitHub repository (local checkout directory, README, or GitHub API
  metadata JSON) into a developer explainer StoryPackage structured as Problem
  -> Architecture -> Measured Benchmark -> Live Demo, complete with file-tree
  and code callouts, benchmark bar visuals, 3 hooks, shot list, timed
  narration, and an interactive storyboard viewer. Use when creating technical
  explainer videos or demos from open-source codebases.
---

# GitHub-Project-to-Story Harness Skill

Use this skill to inspect a real software repository and synthesize an accurate,
benchmark-grounded technical explainer storyboard.

- **Repository:** `https://github.com/ThatAITechGuy/teleion-public-data-and-story-lab`

## Workflow

1. Point the harness at a local repository checkout (or GitHub metadata JSON):
   ```bash
   ./scripts/run.sh \
     --input /path/to/repo \
     --out /path/to/output-dir \
     --source-url "https://github.com/org/repo"
   ```
   Or invoke directly:
   ```bash
   python3 "$HOME/projects/story-harnesses/story_cli.py" github-project-to-story \
     --input /path/to/repo --out <output-dir>
   ```
2. What the harness inspects automatically:
   - Parses `README.md` for project thesis, measured baselines, and quick-start CLI commands.
   - Walks the repository tree (excluding `.git`/`node_modules`/build artifacts) to tabulate languages, key modules, and test harnesses.
   - Inspects recent `git log` commits (when `.git` exists) or pinned manifests (`forks.json`, `samples/report.json`, `package.json`, `LICENSE`).
   - Produces a **Problem -> Architecture -> Measured Benchmark -> Live Demo** arc with terminal code callouts and benchmark bar SVGs.
3. Verify outputs:
   - Confirm `provenance.json` has `"all_passed": true`.
   - Open `storyboard.html` to review technical hooks, code callouts, and exact file citations.
