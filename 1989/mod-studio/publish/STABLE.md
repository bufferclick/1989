# Shipping a player update

A candidate attachment, a Windows compiler tag and a website version label **do not update an installed Android player**. A public update needs a strictly higher Android version code, the permanent `app.buffer.n1989.player` package, the retained owner signing identity, and a non-draft, non-preview `1989-player-vYY.N` release with `1989.apk` and its own `latest.json`.

## Public releases; mod-only changes first

Publish every verified player update on the public stable channel without waiting for a separate request. A workspace APK is not a release. If a release check fails, keep the previous stable download and in-app update channel working, and report which check blocked publication. Do not present a preview as a stable update.

For a mod request, test the `.roto` on the existing public player first. If that player already implements the requested behavior, publish the pack separately and update its catalogue entry; do not bump `version.txt` just to distribute it. For a pack revision, keep its bundle ID. The catalogue's `requiresPlayer` is the **minimum supported player**, not the pack version, the compiler release containing the download, or today's player version. Only raise that minimum for an actual dependency, and name the missing behavior in the changelog. If a new player capability really is needed, publish the supporting player before advertising the dependent pack.

## Public opt-in preview for every new edition

A deliberate `version.txt` bump also starts [the public preview workflow](../../../.github/workflows/1989-public-player-preview.yml). It does **not** upload the stable candidate. It builds the `preview` variant without the owner key, checks its manifest, signer and contents, installs it **beside** the public predecessor on Android 14, and checks both installed APKs and libraries. Only those tested preview bytes go on the public, non-draft `1989-player-preview-vYY.N` prerelease as `1989.apk`. The publisher reads the download back anonymously. There is no `latest.json`, in-place player update or game download on this channel. The stable path below still runs all its original checks independently.

For an edition already bumped but not yet issued as a preview, commit `preview-request.json` here with that `edition` and a positive `attempt` number. Keep the request at the tip until publication. If the device job fails, fix the issue and increment the attempt **only if the preview hasn't been issued**. For a transient publisher error, rerun only the failed job to reuse the tested bytes. Never delete a tag or rebuild and replace an issued APK; use a new edition for a changed download. Ordinary builds and mod-only changes are not release requests.

## Normal stable path

1. Set `previous-stable.txt` to the latest public stable edition. Set `../version.txt` to the new edition in the same push. If an earlier APK was handed out, never issue different bytes at that edition: use the next number. Keep any changed predecessor pack needed for the retained-library test in `../ci/fixtures/`.
2. The version bump starts the Android player/rooms tests, independent clock comparison and **Ship a new player edition and verify the public update**. The last workflow waits for both exact-source runs, validates the recorded stable APK/pack identities and runs the installed-game, recordings and offline library checks. No separate “publish this candidate” request is required. Keep the release-request commit at the branch tip until the publisher has tagged it.
3. Only the publishing job can create a release. It re-reads the tested APK (does not rebuild or re-sign), verifies continuity with the prior public signer, refuses an existing tag or superseded tip and compares the anonymous public downloads with the staged bytes. Automatically issued editions include the original small `tested-player.json` so the next update can verify its predecessor; never distribute the test game.
4. Finally an Android device starts with **only the previous public APK**. It discovers the new release over the live channel, downloads it itself and installs through Android’s confirmation screen. The check reads back the installed APK and compares its digest. Discovery, publication and this production OTA are separate results: check all three before saying an update reached phones.

If checks fail **before publication**, fix the issue and commit a `retry.json` beside this file with `edition` and `retryOf` (the numeric ID of the failed automatic request). This starts fresh player and clock checks on the corrected source and goes through the same publisher. A ticket is ignored on a normal version bump; a retry must refer to a failed request for the same edition on this branch. Never reuse a number for an APK already distributed. If the release is already public and only the production check failed, investigate and repeat that check rather than trying to republish it.

For an infrastructure-only failure you can also rerun the failed device job on the same source, followed by the failed publish workflow. The selector resolves GitHub’s copied success IDs back to the exact job execution that produced the observations, by run, job, start and finish. An earlier failed screenshot archive is not passing evidence.

`edition.json` in the checkout records the last manual selection. Automatic releases restore their selections on disposable runners. The public stable tag and its verified assets tell users which edition is current.

For separately reviewed handoffs, `select_stable.py PLAYER_RUN CLOCK_RUN NEW_FOLDER` prepares receipts for explicit selection via `edition.json` and the versioned results directory. Both paths use the same handoff and publisher. Do not replace an existing tag or asset, change keys, or advertise unfinished downloads on Pages. Mod releases and their compatible catalogue entries are verified separately.
