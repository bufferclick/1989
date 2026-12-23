# 1989.ro.to repository updates

## From GitHub Actions — no local EXE or GitHub CLI

**Live: [1989.ro.to](https://1989.ro.to/) · [26.10 catalogue](https://1989.ro.to/mods/?edition=26.10) · [PR #7](https://github.com/bufferclick/1989roto/pull/7).** The [owner-approved deployment](https://github.com/bufferclick/1989/actions/runs/51417754929) verified the four public releases, merged the exact 19 reviewed paths and observed Pages build `0312544c5bacaa2874ad2299732d03bf956618d8`. Seven public responses matched the merged bytes. A mobile-width Chromium session warmed its HTTP cache on PR #6 **before** merge; the post-merge browser restored that cache, proved the old unversioned module was still cached, and saw the new Fast Intro mod card both on visit and on return. No cache clearing, Firebase sign-in or changes to protected historical downloads. [Deployment receipt](../checks/results/website/26.10/deployment.json).

[PR #6's historical receipt](../checks/results/website/26.9/deployment.json) is unchanged. Review runs can propose but cannot merge. Both one-time deployment workflows require a separate owner ticket locked to the PR, base and reviewed head. Neither ticket authorizes a future release. The clean merge runner receives the existing credential only for the literal approved PR. The [inventory](inventory.json) is reconciled to PR #7; unknown files and guarded historical inputs remain protected. Reviewed updates may fast-forward the existing companion working ref **only if its previous tip is already merged into main**; a conflicting or unmerged branch is never forcibly replaced.

**Published in [PR #5](https://github.com/bufferclick/1989roto/pull/5):** the numbered ROTO illustration is gone from the Downloads header. The three Getting started steps remain. The [approved layout-only review](https://github.com/bufferclick/1989/actions/runs/51310080611) updated 10 audited layout/build/test files including the shared footer revision; the other 67 files, including download binaries, account code and Firebase rules, were unchanged. [Pages built and deployed](https://github.com/bufferclick/1989roto/actions/runs/51310498577) merged `8e71a84dcb589074736454b3c9ac924fa777580f`. This approval covered only that layout. Future full-site previews still require a new owner approval to propose a PR.

1. In **bufferclick/1989 → Settings → Secrets and variables → Actions**, keep `NTENROTO_PAT` as a repository secret. Prefer an expiring **fine-grained** PAT for **bufferclick/1989roto only**: **Contents: read/write**, **Pull requests: read/write**, **Pages: read** (to verify the deployment), plus the standard metadata read permission. No workflow, admin or Firebase privileges are needed. Rotate any token previously pasted into chat or committed. Do not paste tokens into the approval file.
2. Read the latest run's **Summary**. If it lists changes you want, **@bufferclick** can [edit `.github/website-pr.txt`](https://github.com/bufferclick/1989/edit/arena/8537d727-captest/.github/website-pr.txt), replace its entire contents with the **public `OPEN WEBSITE PR …` line** from that summary, and commit **only that file** to the same branch, not `main`. The file is not a secret. This separate owner commit works even when the Actions “Run workflow” button is unavailable because the workflow isn't on the default branch.
3. The next run rechecks the plan and opens or reuses a review PR. Follow **Review on GitHub** in its Summary. **You decide whether to merge.** Only a later Pages build publishes the merged files. If stale or blocked, inspect the new plan rather than forcing it. If you already approved the plan and the publish step failed, **do not edit the approval file again**. Fix the secret in [the source repository’s Actions secrets](https://github.com/bufferclick/1989/settings/secrets/actions). When a run's summary says **Retry available**, click **Re-run all jobs on that run** as @bufferclick. Older runs use their original workflow; use the new linked preview, not an old run that prohibited retries.

The code binds approval to the full companion base commit and the exact sorted operations, modes, paths and file contents. A rerun is **not** a new approval. A retry must match the untouched ticket, full target base and change bytes; GitHub must confirm both a prior failed publish on the owner’s separate ticket commit and that the owner requested the current rerun. Normal source pushes, other users' reruns, forks, PR events, combined approval/source edits, stale plans, conflicts and empty diffs cannot use the PAT. Website builds/tests run on a separate unprivileged runner. Its static output is allowlisted as data; the clean review runner builds the standard-library publisher from the trusted source commit. In the review workflow the PAT is passed only as `GH_TOKEN` to the final approved PR step; it is never put in the website, a Git URL, artifact or approval code. Restrict who can change trusted workflows in the source repository. A GitHub PAT **does not** deploy Firebase rules/Functions or grant 1989 staff roles.

The last line of the public footer is the site revision (starting with `PR #4`), rendered into every route by the shared template. For later updates set `sitePullRequest` in `1989roto/web/package.json` to the companion PR intended to ship that build. This is build metadata, not a live lookup of unrelated or unmerged PRs. If the number changes during review, preview and approve the corrected build before merging.

## Previous Windows delivery · 26.6.2

[Windows x64 EXE](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.2/1989-Site-Care.exe) · [checksums](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.2/SHA256SUMS.txt) · [START HERE](START-HERE.txt)

This edition proposes the GitHub-only site in **bufferclick/1989roto**. The public Firebase web configuration is already included; there is no config prompt and no OAuth secret to enter. [Firebase instructions](../../1989roto/ops/FIREBASE.md) cover the authorized domain, GitHub callback, private database rules and Functions. A Pages PR cannot make those changes in Firebase.

1. Run the EXE with GitHub CLI already signed in on your PC. `--plan` reads the live repo without changing it. `--inventory` and `--self-test` work offline.
2. In interactive mode, review the plan and type the displayed `OPEN PR …` confirmation to propose **exactly that update**. Enter cancels. Open the returned PR and review it; the tool never writes to `main` or merges.
3. After configuring the backend and merging the PR, wait for Pages and test `/account/`. The 26.6.1 cleanup [was already merged](https://github.com/bufferclick/1989roto/pull/1); do not use its EXE for this account update.

## Scope and verification

[26.6.2 release baseline](https://github.com/bufferclick/1989/blob/site-care-v26.6.2/1989/site-care/inventory.json): companion `main@920dd2cb271b938c167c347463232ea884eb2562`, 69 files. The 26.6.2 read-only plan on that tree: **3 add, 23 update, 2 remove, 44 untouched, no conflicts**. The two removals are superseded generated JS chunks. The default plan updates both copies of the public config, the built site, maintained source, rules, handlers, staff-grant helper, tests and operator instructions. Replaying it under the existing Pages exclusions gives all 17 public files, byte-for-byte, of the [standalone web ZIP](https://github.com/bufferclick/1989/releases/tag/roto-v26.6.2), excluding the ZIP's extra `.nojekyll`. Neither that check nor the EXE is a live deployment.

The payload is a small embedded text-only overlay; it does not download or execute remote code or ship another EXE/APK. Git object IDs guard the release feed, binaries, mod, domain and retained artwork. Unknown work is preserved, and edits to managed files or changed guarded inputs block the plan. Identical upstream config edits in both copies of the config are preserved when no override is supplied. Optional `--firebase-config FILE.json` accepts only bounded public Web SDK fields for this project, never operator credentials.

On confirmation the tool uses GitHub CLI to create a tree on the previewed `main`, a commit and a **new review ref**. It checks the base again and never overwrites an existing ref. If PR creation was interrupted after creating the ref, rerun it against the same base. GitHub permissions and branch protection remain in effect. No auto-merge, direct push to main, Firebase deployment or APK patch is implemented.

## Rebuild

Use the `site-care-v26.6.2` source tag to reproduce the released EXE; current source also supports the Actions approval path. Node 22, Go 1.25.5 and Python 3. `build_inputs.py` verifies the four public build inputs and fetches only those pinned Git blobs if absent. No production Firebase credentials are needed.

```sh
python 1989/site-care/build_inputs.py
npm ci --prefix 1989roto/web
node 1989roto/web/build.mjs --release
python 1989/site-care/prepare.py
cd 1989/site-care
go test ./... && go vet ./... && go run . --self-test
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags='-s -w -buildid=' -o 1989-Site-Care.exe .
```

The release workflow runs the EXE on Windows before publication and checks the source against a successful Firebase emulator/browser run. Its tests do not open a PR in the companion repository.
