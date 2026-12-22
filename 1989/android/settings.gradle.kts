pluginManagement {
    repositories {
        google()
        // Hosted runner IPs can hit Maven Central's HTTP 429 limit even on the first build.
        // Use Google's HTTPS mirror of Central for the same pinned coordinates, not a new plugin source.
        if (System.getenv("GITHUB_ACTIONS") == "true") maven("https://maven-central.storage-download.googleapis.com/maven2/")
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        if (System.getenv("GITHUB_ACTIONS") == "true") maven("https://maven-central.storage-download.googleapis.com/maven2/")
        mavenCentral()
    }
}
rootProject.name = "1989"
include(":app")
include(":proof-host")
