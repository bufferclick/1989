# Android player source and build

`app.buffer.n1989.player` is the 1989 Android app. Its first-party source is in this checkout; the top-level `app/` is a different Android project. Open **`1989/android/`** in Android Studio. Its [Gradle source sets](android/app/build.gradle.kts) assemble the following pieces into the `modstudio` variant:

| Part | Source |
| --- | --- |
| Shared library, `.roto` reader, Android integration and release feeds | [Android app](android/app/src/main/) and [distribution source](android/app/src/distribution/) |
| Player screens, catalogue, install/update flow, settings and resources | [Mod Studio](mod-studio/app/src/main/) |
| Game-copy builder and title recipe | [Kotlin and assets](title-build/app/src/main/) and [recipe generator](title-build/tools/) |
| Code compiled into the separate game copy | [Java adapter and its build script](performance-lab/android/) |
| Generated game profiles | [Build pipeline](mod-studio/ci/build.sh): [wake](wake-lab/), [world](world-settings/), [intro](intro-lab/), [rooms and controls](spawn-build/), [visuals](skin-studio/) and [portable settings](local-game/) |

For [**player 26.21**](mod-studio/26.21.md), the [in-game settings guide](game-settings/README.md) explains which changes are live and which need another sign and Android update. It includes the installed-game results for music, local inventory and rendering; [Better Controls](control-studio/README.md) covers two-finger movement, and [TEXTURES](skin-studio/README.md) covers rigged models and mixed installs. The [26.21 release record](checks/results/mod-studio/v26.21/README.md) distinguishes the public player and game updates, retained progress and exact-source feature checks.

## Build an unsigned player

Use a clean checkout on Linux with Bash, JDK 17, Gradle 8.9, Python 3.11 and Android SDK platform 35 / build-tools 35.0.0. Set `JAVA_HOME` and `ANDROID_HOME`. Run from the **repository root**:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r 1989/mod-studio/requirements-build.txt
export RUNNER_TEMP="$(mktemp -d)"
cp /path/to/your/granny-legacy-v1.3.3.apk "$RUNNER_TEMP/granny-legacy-v1.3.3.apk"
bash 1989/mod-studio/ci/build.sh --unsigned-only
gradle -p 1989/android :app:testModstudioUnitTest
```

The output is **`$RUNNER_TEMP/studio/player-unsigned.apk`**. The script checks the supported input, compiles the Java adapter, generates the game profiles and packages the Kotlin app. Running Gradle alone in a fresh checkout skips the profile generation. The [clean-checkout test](../.github/workflows/1989-player-source.yml) inspects the resulting APK; [build and unit-test results](https://github.com/bufferclick/1989/actions/runs/51999384530/job/160775762450) include the normal package ID, compiled host and all 15 mixed layouts.

The game APK is a build input, not the source of the 1989 app. The original game’s Unity project, third-party SDKs and private release signing key are not part of this repository. No publishing credentials are needed to build. A locally signed APK **cannot update** the official app; keep your existing installation and data. For an issued edition, use its `1989-player-v…` [release and matching source tag](https://github.com/bufferclick/1989/releases).
