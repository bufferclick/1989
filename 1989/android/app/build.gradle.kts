plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
// An older build used only in the non-shipping in-place update rehearsal. Never override release metadata.
val checkEdition = providers.gradleProperty("rehearsalEdition").orNull
require(checkEdition == null || gradle.startParameter.taskNames == listOf(":app:assembleRehearsal"))
val edition = checkEdition ?: rootProject.file("version.txt").readText().trim()
require(edition.matches(Regex("[0-9]{2}\\.[1-9][0-9]{0,2}")))
val (year, update) = edition.split('.').map(String::toInt)
android {
    namespace = "app.buffer.n1989"; compileSdk = 35
    defaultConfig {
        applicationId = "app.buffer.n1989"; minSdk = 28; targetSdk = 35
        versionCode = year * 1000 + update; versionName = edition
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    buildTypes.create("rehearsal") {
        initWith(buildTypes.getByName("debug")); applicationIdSuffix = ".updatecheck"
        matchingFallbacks += "debug"
    }
    // Side-by-side edition only. Neither its signer nor its title recipe goes in the daily manager.
    val builderFiles = rootProject.file("../title-build/app/src/main")
    buildTypes.create("titlebuilder") {
        initWith(buildTypes.getByName("release")); applicationIdSuffix = ".titlebuilder"
        matchingFallbacks += "release"
    }
    val studioFiles = rootProject.file("../mod-studio/app/src/main")
    buildTypes.create("modstudio") {
        // The V2 preview used a one-build manager signer. Preserve its private library and game key.
        initWith(buildTypes.getByName("release")); applicationIdSuffix = ".signed"; versionNameSuffix = "-signed.3"
        matchingFallbacks += "release"
    }
    sourceSets["modstudio"].apply {
        java.srcDirs("src/distribution/java", builderFiles.resolve("java"), studioFiles.resolve("java"))
        assets.srcDirs(builderFiles.resolve("assets"), studioFiles.resolve("assets"), rootProject.file("../mods"))
        manifest.srcFile(studioFiles.resolve("AndroidManifest.xml"))
    }
    sourceSets["titlebuilder"].apply {
        java.srcDirs("src/distribution/java", builderFiles.resolve("java"))
        assets.srcDirs(builderFiles.resolve("assets"), rootProject.file("../mods"))
        manifest.srcFile(builderFiles.resolve("AndroidManifest.xml"))
    }
    sourceSets["release"].java.srcDir("src/distribution/java")
    sourceSets["debug"].java.srcDir("src/distribution/java")
    buildFeatures { aidl = true; buildConfig = true }
    sourceSets["androidTest"].assets.srcDir("src/test/resources")
    sourceSets["androidTest"].assets.srcDir(layout.buildDirectory.dir("generated/update-checks"))
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}
dependencies {
    add("modstudioImplementation", "com.android.tools.build:apksig:8.7.3")
    add("modstudioImplementation", "org.lz4:lz4-java:1.8.0")
    add("titlebuilderImplementation", "com.android.tools.build:apksig:8.7.3")
    add("titlebuilderImplementation", "org.lz4:lz4-java:1.8.0")
    implementation("androidx.core:core:1.15.0")
    implementation("dev.rikka.shizuku:api:13.1.5")
    implementation("dev.rikka.shizuku:provider:13.1.5")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test.espresso:espresso-intents:3.6.1")
    androidTestImplementation("androidx.test.uiautomator:uiautomator:2.3.0")
}
