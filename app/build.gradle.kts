plugins { id("com.android.application") }

android {
    namespace = "com.buffer.grannylegacyrm"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.buffer.grannylegacyrm"
        minSdk = 24
        targetSdk = 34
        versionName = providers.gradleProperty("mobileVersion").get()
        versionCode = providers.gradleProperty("mobileVersionCode").get().toInt()
    }
    androidResources { noCompress += listOf("mp3", "mp4") }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
