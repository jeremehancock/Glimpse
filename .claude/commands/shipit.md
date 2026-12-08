---
name: "Shipit"
description: Carry a change from implemented to released - commit, PR, archive, resync - without skipping a step
allowed-tools: Bash(git:*), Bash(gh:*), Bash(openspec:*), Bash(make:*), Bash(ruff:*), Bash(pytest:*), Bash(npx:*), Read, Edit, Grep, Glob
category: Workflow
tags: [workflow, release, git, openspec]
---

Carry a change the rest of the way: commit, push, archive, PR, and resync `dev`.

This exists so the steps after `/openspec-apply-change` don't have to be remembered. Run
`/shipit` at any point and it works out where things stand and does the next right
thing. Run it again later and it picks up where it left off.

**Do not follow these as a fixed sequence.** Detect the current state first, then
act. A change may arrive here half-done — tasks left, or committed but not
archived, or a PR already merged — and starting from step 1 every time would
redo work or skip what actually matters.

## Step 1 — Establish state

Run these together and read the answers before doing anything:

```bash
openspec list --json                          # active changes + progress
git status --porcelain                        # uncommitted work
git branch --show-current                     # expect: dev
git fetch origin
git log --oneline origin/main..origin/dev     # unpushed/unmerged commits
git log --oneline origin/dev..origin/main     # dev behind main?
gh pr list --state open --json number,title   # PR already open?
cat VERSION && gh release view --json tagName --jq .tagName
```

## Step 2 — Pick the next action from the state

| State | Do this |
| --- | --- |
| Active change, tasks incomplete | Stop. Tell the user to run `/openspec-apply-change` first — `/shipit` does not write code. |
| Uncommitted changes | Run the toolchain gate, then the docs gate (both below), then commit. |
| Commits on `dev` not pushed | Push to `dev`. CI publishes `bozodev/glimpse-media-viewer:dev`; make sure it really did ("Making sure the publish ran", below). |
| Change complete, not archived, `:dev` not yet validated | **Ask the user to test the `:dev` image.** Do not archive before they confirm. |
| `:dev` validated, `VERSION` equals the latest release tag | **Bump `VERSION` (below).** Do this before archiving, so the release ships as one PR. |
| `:dev` validated and `VERSION` bumped, change still active | `openspec archive <change> --yes`, then commit and push the archive. |
| No active change, `dev` ahead of `main`, no open PR | Create the PR (below). |
| PR open, not merged | Stop. Report the URL and wait — merging is the user's call. |
| PR merged, `dev` behind `main` | Make sure `main`'s publish ran and finished ("Making sure the publish ran"), then resync (below). Never resync first. |
| All refs aligned, no active change | Done. Report the final state. |

## The toolchain gate

Before any commit:

```bash
make lint && make test
```

- `make lint` runs `ruff check`, `ruff format --check`, `eslint`, and
  `prettier --check`. Formatting failures are fixed with `make fmt`, never by
  editing around them.
- `make test` runs `pytest`.

Both must pass. Report failures; do not commit around them. CI runs exactly
these on every push, plus a Docker build and a container smoke test — a red CI
publishes nothing.

**A Dockerfile or entrypoint change is not covered by the gate.** CI builds the
image only *after* you push, so build and smoke-test it locally first — see
[docs/docker.md](../../docs/docker.md).

## The docs gate

Before committing, check whether the change makes anything in `README.md` or
`docs/` stale, and fix it in the **same** commit. Docs drift silently: nothing
fails when they fall out of sync, so the only defense is checking every time.

Look at what actually changed across the whole change, not just the last edit:

```bash
git diff --stat origin/main..HEAD; git diff --stat   # committed + uncommitted
```

Then, for each changed area, read the doc that describes it and confirm it still
matches. Common triggers — treat as prompts to go read, not a whitelist:

| A change touching… | Re-read and reconcile… |
| --- | --- |
| `docker-compose.yml`, or anything that reads an env var it names | The README config tables **and** the frozen-compose rule in `CLAUDE.md`. An existing user's compose file must still run the app unchanged. |
| `config/entrypoint.sh` or the `config.json` contract | `docs/docker.md` (the config.json schema) and the README "How It Works" section |
| `scripts/` — the fetchers, the snapshot schema, exclusions | README "Manual Data Update", "Library Exclusion", and the project-structure tree |
| `web/` — features, layout, overlays, the PWA | README feature list |
| `.github/workflows/*` (CI/publish behavior, tags, release flow) | `docs/development-workflow.md` (Branches & tags, Promoting & releasing) and the README "Docker images" section |
| `Makefile`, `pyproject.toml`, `package.json` (the quality gates) | the toolchain commands in `docs/development-workflow.md` and the gate section of `CLAUDE.md` |
| `.claude/commands/*` or the OpenSpec flow | the command tables in `docs/development-workflow.md`, and the `/shipit` section of `CLAUDE.md` |
| `Dockerfile`, the Python version, or the image build | `docs/docker.md` and the Python version named in `README.md` / `openspec/config.yaml` |
| Conventions, gates, or workflow rules an agent must follow | `CLAUDE.md` — it is loaded into every session, so a stale rule there misleads silently |
| A new top-level directory or moved layout | the "Project Structure" tree in `README.md` and the repo layout in `docs/development-workflow.md` |

Rules:

- If a doc is stale, **update it now** and include it in the commit. Prefer a
  minimal, accurate edit over a rewrite; match the surrounding voice.
- If the docs were already updated as part of the work, confirm they cover the
  final state and move on.
- If nothing user-facing or documented changed (internal refactor, tests only),
  say so explicitly — "docs gate: no user-facing surface changed" — and proceed.
  Do not invent doc changes to look thorough.
- When it is genuinely unclear whether something is worth documenting, ask the
  user rather than guessing either way.

Run this gate again before creating the PR, as a final sweep over the full
`origin/main..dev` diff — later commits (the VERSION bump, the archive) can
themselves change what the docs should say.

## Bumping VERSION

Do this **after** the user has validated `:dev` and **before** archiving, so the
bump, the code, and the archived specs all reach `main` in one PR.

Compare `VERSION` against the latest release tag. If they are equal and `dev`
carries commits `main` does not, the work is unreleased and needs a bump:

```bash
cat VERSION
gh release view --json tagName --jq .tagName
git log --oneline origin/main..dev
```

**Never bump silently, and never pick the number alone.** Use the
**AskUserQuestion tool** to offer patch / minor / major with the current value
and what each would become. Recommend one based on what actually changed — a bug
fix is a patch; a new capability is a minor — but the call is the user's.

Then write the file, run the toolchain, and commit it on its own:

```bash
git commit -m "Version bump"
```

**Do not skip this because the change looks small.** If `VERSION` still matches
the latest tag when the PR merges, CI publishes `:latest` and stops — no pinned
image, no `v<version>` tag, and no GitHub Release. Users pinned to a version tag
are simply never offered the update, and there is no changelog entry for the
work. Nothing errors; the release just quietly doesn't happen.

If the user says the change should not be released at all — internal tooling,
docs, a follow-up to something already shipped — that is a legitimate answer.
Skip the bump, and say plainly in the PR that merging refreshes `:latest` only.

## Creating the PR

Never open a PR while an OpenSpec change is still active — the archive commit
belongs in the same PR, or `main` ends up with the code while its specs still
describe the old behavior.

```bash
gh pr create --base main --head dev --title "<subject>" --body-file <file>
```

Write the body to a scratchpad file rather than inline. Cover: why (the problem,
not the patch), what changed, how it was verified, and the release impact.

**State the release impact explicitly.** Compare `VERSION` against the latest
release tag:

- `VERSION` newer than the latest tag → merging publishes `:latest`, the pinned
  `:<version>`, a `v<version>` tag, and a GitHub Release.
- `VERSION` equals the latest tag → merging refreshes `:latest` only.

**If the change touched `docker-compose.yml` or any variable it names, say so in
the PR body and state what an existing user has to do.** The answer is normally
"nothing" — that is the constraint — but it has to be checked and written down,
not assumed.

## Making sure the publish ran

Publishing is its own workflow (`docker-publish.yml`) that GitHub starts when CI finishes for a push (a
`workflow_run` trigger). GitHub sometimes starts it very late or not at all, and until it does there is
no failed run and no skipped run, nothing. It has happened twice:

- Episodarr, 2026-12-02: one push to `dev`, CI passed, and `Publish :dev` didn't start for about 10
  minutes (it came at last, a minute after one was started by hand).
- Marquee v2.16.2, 2026-12-02: the resync pushed `dev` about a minute after the release merge, two CI runs
  for the same commit finished close together, and only `Publish :dev` followed. `Publish :latest` and the
  GitHub release never ran.

Both happened during a GitHub incident ("Incident with Webhooks and Actions", Actions in major outage, opened
16:26 UTC that day), so the cause was GitHub, not these workflows. When a publish is late, check GitHub's
status and tell the owner what it says:

```bash
curl -s https://www.githubstatus.com/api/v2/summary.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['status']['description']); [print(c['name'], c['status']) for c in d['components'] if c['status'] != 'operational']"
```

So never assume a publish ran. After every push that should publish (a push to `dev`, a merge to `main`):

1. Watch that push's CI run to the end: `gh run watch <id> --exit-status`.
2. Wait up to 3 minutes for a publish run created after CI finished (use a Monitor or an until-loop, not
   chained sleeps):
   ```bash
   gh run list --workflow docker-publish.yml --limit 3 --json databaseId,createdAt,status,conclusion,displayTitle
   ```
   Match a run to your push by `createdAt` (after CI finished), never by `headSha` or `headBranch`. A run
   started by another workflow finishing is labelled with `main` and the default branch's latest commit,
   even when it publishes `:dev` for the new `dev` commit. Its `displayTitle` (`Publish :dev` or
   `Publish :latest`) says which tag it publishes; to see the commit it built, read the `ref:` of its
   checkout step in `gh run view <id> --log`. Filtering by your own commit finds nothing and makes a
   publish that already ran look missing (Marquee, 2026-12-08), which invites starting a second one.
3. If none started, start it by hand on the same branch. This is the workflow's own manual override and
   builds the branch's current commit (on `main` with a new `VERSION`, it does the full release):
   ```bash
   gh workflow run docker-publish.yml --ref <dev or main>
   ```
   Only do this when CI passed for the branch's current commit. Tell the owner it was started by hand
   and why. If the automatic one turns up late afterwards, it publishes the same commit again, which is
   harmless (publishes for a branch queue, they never overlap). If the command is refused, hand it to the owner as `! <command>`.
4. Watch the publish to the end, then check the tag really moved: `last_updated` from
   `curl -s https://hub.docker.com/v2/repositories/bozodev/glimpse-media-viewer/tags/<dev or latest>` is after the run
   started. For a release, also `gh release view v<version>`.

Report the tag as published only after step 4.

## Resyncing after a merge

**First, wait for `main`'s publish to finish** (see "Making sure the publish ran": `Publish :latest` and, for a release, the GitHub release). Only then push `dev`. Pushing `dev` right after the merge is what stopped Marquee v2.16.2's release from publishing.

```bash
git checkout dev && git fetch origin && git merge --ff-only origin/main && git push
git fetch origin main:main    # refresh the local main ref without checking it out
```

Merge `origin/main`, not `main` — the local branch is stale because this workflow
never checks it out, and merging it reports "Already up to date." while syncing
nothing.

If `--ff-only` aborts, `dev` has commits `main` lacks. Do not force it. Find out
what they are and say so.

## Guardrails

- **Never merge a PR.** Open it, report the URL, stop. Merging is the user's.
- **Never archive before the user has validated `:dev`.** Archiving rewrites
  `openspec/specs/`, which is the source of truth.
- **Never commit with a failing toolchain.** Report and stop.
- **Never commit a change to `docker-compose.yml` without saying so out loud.**
  It is the one file in this repo that existing users have a copy of. Breaking
  it breaks every install at once, and nothing in CI catches it.
- **Never commit a documented behavior change with stale docs.** Run the docs
  gate; fix `README.md`/`docs/` in the same commit, or state plainly that no
  documented surface changed.
- **Never skip the archive** to get a PR out faster. Code and specs ship together.
- **Never open a release PR without checking `VERSION`.** Equal to the latest tag
  means no release will be cut. Say so explicitly, and confirm that is intended.
- If the state is ambiguous, say what is ambiguous and ask. Do not guess.

## Finish

Report: what was done, what is still outstanding, and the one thing the user
needs to do next. If everything is aligned, show the final state — refs, VERSION
versus latest release, spec validation, open PRs.
