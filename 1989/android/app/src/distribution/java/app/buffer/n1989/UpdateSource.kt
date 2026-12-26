package app.buffer.n1989

internal val managerSource: ManagerSource = GitHubManager

internal const val modCatalogueOrigin="https://1989.ro.to/"
internal fun <T> readModRelease(url:String,read:(java.io.InputStream)->T):T=GitHubManager.modFile(url,read)

internal const val publicModListings="https://modsfor1989-default-rtdb.europe-west1.firebasedatabase.app/catalog.json"

internal fun readOfficialMods() = GitHubManager.officialMods()
