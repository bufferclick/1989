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
