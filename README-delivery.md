# AI Project Delivery System

This repository hosts the control plane for a conservative, test-gated project delivery dispatcher.

## Safety model

- Only explicit entries in `registry/projects.json` can be dispatched.
- Every destination entry starts disabled. An entry can be enabled only after its source mapping, destination path, reproducible tests and branch policy are reviewed.
- Tests run before a destination delivery branch is pushed.
- Delivery creates a unique `automation/delivery-<project-id>-<run-id>` branch and opens a pull request.
- No force pushes, direct writes to base branches, automatic merges, or branch-protection bypasses.
- The workflow's `GITHUB_TOKEN` is read-only. Cross-repository write access is supplied only by `PROJECT_DISPATCH_TOKEN` in the protected `project-delivery` environment.

## Repository inventory

The registry now includes 12 project repositories across both connected accounts:

- `auraecosystem`: `lmlm`, `Fadaka-blockchain`, `Fadakabitcoin-qt`, `web4-OS`, `auraxlsl`.
- `web4hub`: `Lmlm`, `OmniSkel-AI`, `Neomindmodel`, `Voltron`, `Auraxlsl`, `web4-publisher`, `GODruntime`.

For these entries, repository metadata, default branch, and repository push permission were checked using the matching connected account. Branch names and workflow files were also inspected where recorded in the registry. All 12 remain disabled: no source-directory-to-destination mapping or approved test commands have been configured.

Branch-protection reads returned HTTP 403 for the inspected destination branches. That is an integration permission limitation, not evidence that branches are unprotected. The dispatcher therefore never attempts direct base-branch writes and requires a pull request for human review.

## Enable a project

For each registry entry, establish and review:

1. The exact source directory inside this control-plane checkout.
2. The destination repository and intended target path.
3. The real test commands that run from the source directory.
4. The destination default branch and branch-protection/ruleset requirements.
5. That the token has the minimum required access to that exact repository.

Then set `source_path`, `target_path`, `test_commands`, and `enabled: true`. The dispatcher rejects enabled entries without a source directory or test commands.

## Credentials and run procedure

1. Create a fine-grained token limited to the intended destination repositories, with Contents read/write and Pull requests read/write.
2. Add it as `PROJECT_DISPATCH_TOKEN` in GitHub Actions environment `project-delivery`. Do not put credentials in the repository.
3. Review the registry and run **Actions → Project delivery dispatcher → Run workflow**.
4. Inspect generated pull requests and their checks. Merge manually only after review.

The initial registry is intentionally non-dispatchable until the source mappings and tests are real. This prevents the control plane from copying unrelated files into project repositories.
