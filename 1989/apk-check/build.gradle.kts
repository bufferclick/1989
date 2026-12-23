plugins { id("com.android.application") version "8.7.3" }
android {
    namespace = "app.buffer.n1989.apkcheck"
    compileSdk = 35
    defaultConfig {
        // Independent install: the 1.0 checker used a one-build certificate.
        applicationId = "app.buffer.n1989.playtest"
        minSdk = 28; targetSdk = 35; versionCode = 2; versionName = "1.1"
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
}
dependencies { testImplementation("junit:junit:4.13.2") }
