# 1989 Site Care · GitHub account update (26.6.2)

[Windows x64 EXE](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.2/1989-Site-Care.exe) · [checksums](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.2/SHA256SUMS.txt) · [START HERE](START-HERE.txt)

This edition proposes the GitHub-only site in **bufferclick/1989roto**. The public Firebase web configuration is already included; there is no config prompt and no OAuth secret to enter. [Firebase instructions](../../1989roto/ops/FIREBASE.md) cover the authorized domain, GitHub callback, private database rules and Functions. A Pages PR cannot make those changes in Firebase.

1. Run the EXE with GitHub CLI already signed in on your PC. `--plan` reads the live repo without changing it. `--inventory` and `--self-test` work offline.
2. In interactive mode, review the plan and type the displayed `OPEN PR …` confirmation to propose **exactly that update**. Enter cancels. Open the returned PR and review it; the tool never writes to `main` or merges.
3. After configuring the backend and merging the PR, wait for Pages and test `/account/`. The 26.6.1 cleanup [was already merged](https://github.com/bufferclick/1989roto/pull/1); do not use its EXE for this account update.

## Scope and verification

[Audited baseline](inventory.json): companion `main@920dd2cb271b938c167c347463232ea884eb2562`, 69 files. The 26.6.2 read-only plan on that tree: **3 add, 23 update, 2 remove, 44 untouched, no conflicts**. The two removals are superseded generated JS chunks. The default plan updates both copies of the public config, the built site, maintained source, rules, handlers, staff-grant helper, tests and operator instructions. Replaying it under the existing Pages exclusions gives all 17 public files, byte-for-byte, of the [standalone web ZIP](https://github.com/bufferclick/1989/releases/tag/roto-v26.6.2), excluding the ZIP's extra `.nojekyll`. Neither that check nor the EXE is a live deployment.

The payload is a small embedded text-only overlay; it does not download or execute remote code or ship another EXE/APK. Git object IDs guard the release feed, binaries, mod, domain and retained artwork. Unknown work is preserved, and edits to managed files or changed guarded inputs block the plan. Identical upstream config edits in both copies of the config are preserved when no override is supplied. Optional `--firebase-config FILE.json` accepts only bounded public Web SDK fields for this project, never operator credentials.

On confirmation the tool uses GitHub CLI to create a tree on the previewed `main`, a commit and a **new review ref**. It checks the base again and never overwrites an existing ref. If PR creation was interrupted after creating the ref, rerun it against the same base. GitHub permissions and branch protection remain in effect. No auto-merge, direct push to main, Firebase deployment or APK patch is implemented.

## Rebuild

Node 22, Go 1.25.5 and Python 3. `build_inputs.py` verifies the four public build inputs and fetches only those pinned Git blobs if absent. No production Firebase credentials are needed.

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
