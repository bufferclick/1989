plugins { id("com.android.application") }

android {
    namespace = "com.buffer.grannylegacyrm"
    compileSdk = 34
    ndkVersion = "28.2.13676358"
    defaultConfig {
        applicationId = "com.buffer.grannylegacyrm"
        minSdk = 24
        targetSdk = 34
        versionName = providers.gradleProperty("mobileVersion").get()
        versionCode = providers.gradleProperty("mobileVersionCode").get().toInt()
    }
    sourceSets.getByName("main").assets.srcDir(layout.buildDirectory.dir("houseAssets"))
    sourceSets.getByName("main").jniLibs.srcDir(layout.buildDirectory.dir("rustJniLibs"))
    androidResources { noCompress += listOf("mp3") }
}
// Fail rather than silently packaging an empty NativeActivity.
tasks.register("checkRustLibraries") {
    doLast {
        for (abi in listOf("arm64-v8a", "armeabi-v7a", "x86_64")) {
            check(layout.buildDirectory.file("rustJniLibs/$abi/librustlegacy.so").get().asFile.isFile) {
                "Missing Rust library for $abi. Run tools/build-native.sh first."
            }
        }
    }
}
tasks.named("preBuild").configure { dependsOn("checkRustLibraries") }

// Rebuild mobile chunks when (and only when) their original PC inputs change.
// Requires Python 3.11+ with numpy and Pillow; no Unity editor or Windows tools.
val stageHouse by tasks.registering(Exec::class) {
    val dst = layout.buildDirectory.dir("houseAssets")
    inputs.dir(rootProject.file("art/pc/level1"))
    inputs.file(rootProject.file("docs/pc-reference/gameplay/level1.json.gz"))
    inputs.file(rootProject.file("tools/stage_level.py"))
    inputs.files(listOf("level_motion", "prop_motion", "book_room", "cabinet").map { rootProject.file("tools/$it.py") })
    outputs.dir(dst)
    commandLine("python3", rootProject.file("tools/stage_level.py"), dst.get().asFile)
}
tasks.named("preBuild").configure { dependsOn(stageHouse) }
