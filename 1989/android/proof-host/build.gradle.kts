// Instrumentation fixture only. This module is never a distribution artifact.
plugins { id("com.android.application") }
android {
    namespace = "app.buffer.n1989.capturefixture"; compileSdk = 35
    defaultConfig { applicationId = "app.buffer.n1989.capturefixture"; minSdk = 28; targetSdk = 34; versionCode = 1; versionName = "1.0" }
}
