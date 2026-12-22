# 1989 Site Care

**[Download 1989-Site-Care.exe (Windows x64)](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.1/1989-Site-Care.exe)** · [SHA256SUMS.txt](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.1/SHA256SUMS.txt) · [Windows test and release verification](https://github.com/bufferclick/1989/actions/runs/51128706835).

The released EXE is 6,816,768 bytes; SHA-256 `e92a2ec7c4cf87672a55857969a1f9c698a21f15ba08c33e12015de2ed01375b`. It ran on Windows Server 2022; an independent local cross-build matched the published file. The live, read-only plan against companion `main@6cd4ea6`, without a web config override, returned **12 add, 25 update, 26 remove, 32 untouched; 0 conflicts**. No companion review branch or PR was created during verification. Replaying this exact plan against the inspected tree and applying the declared Pages exclusions left the same 17 public paths and Git blob IDs as the [26.6.1 standalone export](https://github.com/bufferclick/1989/releases/tag/roto-v26.6.1), excluding only the export’s extra `.nojekyll`. This checks the intended output, not a live Pages deployment.

A Windows x64 console utility for **bufferclick/1989roto only**. See [START-HERE.txt](START-HERE.txt) for user instructions. Run `--plan` with GitHub CLI to inspect the live tree, or `--inventory` for an offline preview. Neither writes. The [inspected snapshot](inventory.json) contains names and Git object IDs, not credentials or GitHub user data.

## Design

`prepare.py` creates a small, text-only embedded patch from the maintained companion sources and release build. It does not download/execute an updater, bundle a game/APK/compiler/other EXE, or accept arbitrary repository ZIPs. Runtime files and maintained sources are matched to the inspected tree. Retirements use exact paths **and** original blob IDs. The compiler download, stock manager download, feed, mod, CNAME and retained PNG are protected. The old publisher and stale source/build copies are retired, not all development files. Unrelated work stays in place. In a mixed source+Pages repo the new `_config.yml` replaces the empty `.nojekyll` bypass; a pure `web/dist` export still has `.nojekyll`.

After typed confirmation on the operator's PC, the GitHub CLI creates a tree based on the reviewed `main` commit, a commit with that parent and a **new review ref**. It checks the base again, won't update any existing ref, and opens (or reports) a PR. Closed/changed branches, foreign repos, unexpected Pages settings or conflicts are not overridden. No merge, force push, delete-ref or Firebase deploy operation is implemented. Normal review/branch protection stays in force. If the PR request is interrupted after branch creation, rerunning on the same base can open it from the same unchanged review ref.

`--firebase-config` accepts a bounded JSON object containing only public Web SDK fields, pins the project/origins, and writes only the required public fields. `DISCOVER` is optional, uses the single fixed project HTTPS endpoint, has a timeout, does not follow redirects, and never uses GitHub credentials. Signup on an unconfigured installation stays explicitly unavailable; neither a URL nor a simulated test provisions Firebase.

## Rebuild and test (from the manager repository root)

Use Node 22, Go 1.25.5 and Python 3. With the companion downloads already present, `build_inputs.py` verifies them; on a clean CI checkout it obtains just the four pinned public inputs using GitHub CLI.

```sh
python 1989/site-care/build_inputs.py
npm ci --prefix 1989roto/web
node 1989roto/web/build.mjs --release
python 1989/site-care/prepare.py
cd 1989/site-care
go test ./... && go vet ./...
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags='-s -w -buildid=' -o 1989-Site-Care.exe .
```

Tests cover the scoped plan, unknown files, edited blobs, preserved downloads/config, special file types, repeated runs, stale heads, permissions and PR-only mutations (in-memory GitHub). The release workflow executes the compiled EXE on Windows without credentials; it never applies this tool to the live companion repo.
