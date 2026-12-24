plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
// An older build used only in the non-shipping in-place update rehearsal. Never override release metadata.
val checkEdition = providers.gradleProperty("rehearsalEdition").orNull
require(checkEdition == null || gradle.startParameter.taskNames == listOf(":app:assembleRehearsal"))
val edition = checkEdition ?: rootProject.file("version.txt").readText().trim()
require(edition.matches(Regex("[0-9]{2}\\.[1-9][0-9]{0,2}")))
val (year, update) = edition.split('.').map(String::toInt)
val playerTrack = providers.gradleProperty("playerTrack").orElse("preview").get()
require(playerTrack in setOf("stable", "preview", "fixture"))
val playerEdition = rootProject.file("../mod-studio/version.txt").readText().trim()
require(playerEdition.matches(Regex("[0-9]{2}[.][1-9][0-9]{0,2}")))
val fixtureEdition = providers.gradleProperty("playerFixtureEdition").orNull
require(fixtureEdition == null || (playerTrack == "fixture" && fixtureEdition == "26.13"))
val playerVersion = fixtureEdition ?: playerEdition
// An independently installed test host for the standalone room mod. Never put
// the lab recipe in an ordinary player or give this build the stable package ID.
val roomTrial = providers.gradleProperty("roomSelectorTrial").orNull == "true"
require(!roomTrial || (playerTrack == "preview" && gradle.startParameter.taskNames == listOf(":app:assembleModstudio")))
android {
    namespace = "app.buffer.n1989"; compileSdk = 35
    defaultConfig {
        applicationId = "app.buffer.n1989"; minSdk = 28; targetSdk = 35
        versionCode = year * 1000 + update; versionName = edition
        // Also consumed by the host build, so an oversized built-in adapter fails there,
        // not minutes later while packaging a user’s signed game. Never a value from a pack.
        val hostLimit = rootProject.file("../performance-lab/android/host-max-bytes.txt").readText().trim().toInt()
        require(hostLimit in 1024..65536)
        buildConfigField("int", "MAX_GAME_HOST_BYTES", hostLimit.toString())
        buildConfigField("boolean", "ROOM_SELECTOR_TRIAL", roomTrial.toString())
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
        initWith(buildTypes.getByName("release"))
        applicationIdSuffix = when (playerTrack) {
            "stable" -> ".player"; "fixture" -> ".player.rehearsal"; else -> if(roomTrial) ".player.previewroomtrial" else ".player.preview" + playerEdition.replace(".", "")
        }
        manifestPlaceholders["playerNetwork"] = if (playerTrack == "fixture") "@xml/rehearsal_network" else "@xml/player_network"
        matchingFallbacks += "release"
    }
    sourceSets["modstudio"].apply {
        java.srcDirs(if (playerTrack == "fixture") "src/rehearsal/java" else "src/distribution/java", builderFiles.resolve("java"), studioFiles.resolve("java"))
        res.srcDir(studioFiles.resolve("res")); if (playerTrack == "fixture") res.srcDir("src/rehearsal/res")
        assets.srcDirs(builderFiles.resolve("assets"), studioFiles.resolve("recipes"), layout.buildDirectory.dir("generated/player-world"))
        if(roomTrial) assets.srcDir(layout.buildDirectory.dir("generated/test-room-selector"))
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
androidComponents.onVariants(androidComponents.selector().withBuildType("modstudio")) { variant ->
    variant.outputs.forEach { out ->
        out.versionName.set(playerVersion)
        val (y, n) = playerVersion.split('.').map(String::toInt); out.versionCode.set(y * 1000 + n)
    }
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
