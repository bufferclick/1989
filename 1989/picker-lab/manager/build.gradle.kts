plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
// Build the same stack and validator as the real manager, not a lab-only reimplementation.
val core = tasks.register<Sync>("copyStackCore") {
    from("../../android/app/src/main/java/app/buffer/n1989") { include("Library.kt", "PackageFormat.kt") }
    into(layout.buildDirectory.dir("generated/stackCore"))
}
android {
    namespace = "app.buffer.n1989.fileslab"; compileSdk = 35
    defaultConfig { applicationId = "app.buffer.n1989.fileslab"; minSdk = 28; targetSdk = 34; versionCode = 1; versionName = "1.0" }
    sourceSets["main"].java.srcDir(layout.buildDirectory.dir("generated/stackCore"))
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
tasks.named("preBuild") { dependsOn(core) }
