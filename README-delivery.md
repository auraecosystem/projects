# AI Project Delivery System

This repository hosts the control plane for a conservative, test-gated project delivery dispatcher.

## Safety model

- Only explicit entries in `registry/projects.json` can be dispatched.
- Entries remain disabled until repository ownership/access, source mapping, destination branch, and test commands have been verified.
- Tests run before a target branch is pushed.
- Delivery creates a dedicated `automation/delivery-<project-id>` branch and opens a pull request.
- No force pushes, direct writes to base branches, automatic merges, or branch-protection bypasses.
- The workflow has read-only `GITHUB_TOKEN` permissions. Cross-repository write access is supplied only by the environment secret `PROJECT_DISPATCH_TOKEN`.
- Configure that secret as a fine-grained PAT limited to the exact target repositories, with Contents: read/write and Pull requests: read/write. Do not use a broad classic token.

## Current verified inventory

The initial registry contains two repositories whose metadata, default branch, README, and push permission were verified through the connected `auraecosystem` account: `auraecosystem/lmlm` and `auraecosystem/Fadaka-blockchain`. They remain disabled because no source-directory mapping or test commands have been established.

Five projects surfaced in the `web4hub` repository listing, but authenticated content reads returned 404 and the linked account could not establish write access during this run. They are recorded as disabled candidates, not as writable destinations.

## Enable a project

For each registry entry, first inspect the destination repository and establish:
1. The correct repository and base branch.
2. A source directory inside this control-plane checkout containing the intended project payload.
3. A non-empty list of reproducible test commands that execute from that source directory.
4. The exact destination path.

Then set `source_path`, `target_path`, `test_commands`, and `enabled: true`. The dispatcher refuses enabled entries without a source directory or tests.

## Run

1. Add the fine-grained token as `PROJECT_DISPATCH_TOKEN` in GitHub Actions environment `project-delivery`.
2. Review registry entries and branch protections.
3. Run **Actions → Project delivery dispatcher → Run workflow**.
4. Inspect each generated pull request and its checks. Merge manually only after review.

The first run is intentionally a validation-only outcome while all registry entries remain disabled. This prevents the control plane from copying unrelated files into project repositories.
