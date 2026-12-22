plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "app.buffer.n1989"; compileSdk = 35
    defaultConfig { applicationId = "app.buffer.n1989"; minSdk = 28; targetSdk = 35; versionCode = 26001; versionName = "26.1" }
    buildFeatures { aidl = true }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    implementation("dev.rikka.shizuku:api:13.1.5")
    implementation("dev.rikka.shizuku:provider:13.1.5")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}
