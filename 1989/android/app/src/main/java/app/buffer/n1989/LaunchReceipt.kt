package app.buffer.n1989

import android.content.Context
import android.os.Bundle
import org.json.JSONObject
import java.util.UUID

/** One local receipt. A successful Activity launch or file read is never an application ACK. */
internal object LaunchReceipt {
    const val EXTRA = "app.buffer.n1989.LAUNCH_ID"
    const val SUBTITLE = "overlay/menu/subtitle.txt"
    const val ACK = "applied"
    private const val WINDOW = 10 * 60 * 1000L
    const val STORE = "1989.launch"
    private fun prefs(c: Context) = c.getSharedPreferences(STORE, 0)
    private fun load(c: Context) = prefs(c).getString("receipt", null)?.let(::JSONObject)
    private fun save(c: Context, j: JSONObject) { check(prefs(c).edit().putString("receipt", j.toString()).commit()) }
    fun clear(c: Context) = synchronized(Library.lock) { prefs(c).edit().clear().commit() }
    private fun stamp(items: List<Library.Item>) = PackageFormat.digest(items.filter { it.on }.joinToString("\n") { it.manifest.toString() }.toByteArray())

    fun begin(c: Context, pkg: String, items: List<Library.Item>): String = synchronized(Library.lock) {
        require(Game.selected(c) == pkg)
        val id = UUID.randomUUID().toString()
        save(c, JSONObject().put("token", id).put("package", pkg).put("time", System.currentTimeMillis())
            .put("stack", stamp(items)).put("supported", Game.supports(c, pkg)).put("count", items.count { it.on })
            .put("opened", JSONObject()).put("applied", JSONObject()))
        id
    }
    fun failed(c: Context, id: String) = synchronized(Library.lock) {
        load(c)?.takeIf { it.optString("token") == id }?.let { save(c, it.put("failed", true)) }
    }
    private fun active(c: Context, pkg: String, id: String?, items: List<Library.Item>): JSONObject? {
        if (id == null) return null
        return load(c)?.takeIf { j -> j.optString("token") == id && j.optString("package") == pkg &&
            j.optBoolean("supported") && !j.optBoolean("failed") && System.currentTimeMillis() - j.getLong("time") in 0L..WINDOW &&
            j.getString("stack") == stamp(items) }
    }
    fun opened(c: Context, pkg: String, token: String?, path: String, winner: String, items: List<Library.Item>) = synchronized(Library.lock) {
        active(c, pkg, token, items)?.let { j ->
            val opened = j.getJSONObject("opened")
            if (opened.length() < 128 || opened.has(path)) { opened.put(path, winner); save(c, j) }
        }
    }
    /** Called only after the provider verified the caller UID and current paired signer. */
    fun applied(c: Context, pkg: String, token: String?, path: String, items: List<Library.Item>): Bundle = synchronized(Library.lock) {
        require(PackageFormat.path.matches(path))
        val j = active(c, pkg, token, items) ?: throw IllegalStateException("Inactive launch or changed stack")
        val owner = j.getJSONObject("opened").optString(path)
        val item = items.firstOrNull { it.on && it.id == owner } ?: throw IllegalStateException("Resource was not opened for this launch")
        val ack = j.getJSONObject("applied"); val first = !ack.has(path)
        ack.put(path, owner); j.put("lastPath", path); save(c, j)
        if (first) android.os.Handler(android.os.Looper.getMainLooper()).post {
            android.widget.Toast.makeText(c, "Game confirmed: ${item.manifest.getString("title")}", android.widget.Toast.LENGTH_SHORT).show()
        }
        Bundle().apply { putBoolean("accepted", true) }
    }
    fun describe(c: Context, pkg: String?, items: List<Library.Item>): String = synchronized(Library.lock) {
        val j = load(c)?.takeIf { it.optString("package") == pkg } ?: return@synchronized "No launch recorded."
        when {
            j.optBoolean("failed") -> "Android could not open the selected game."
            j.getString("stack") != stamp(items) -> "Stack changed since the last launch. Launch again to check this stack."
            j.getInt("count") == 0 -> "Launch requested with no enabled mods."
            !j.getBoolean("supported") -> "Launch requested. The game has not declared ROTO support; no mod application confirmed."
            j.getJSONObject("applied").length() > 0 -> {
                val a = j.getJSONObject("applied"); val path = j.getString("lastPath")
                val name = items.firstOrNull { it.id == a.getString(path) }?.manifest?.getString("title") ?: a.getString(path)
                "Game confirmed: $name ($path). ${a.length()} resource(s) acknowledged on the last launch."
            }
            j.getJSONObject("opened").length() > 0 -> "The game opened overlay data. It has not confirmed applying it."
            System.currentTimeMillis() - j.getLong("time") !in 0L..WINDOW -> "The game did not confirm applying any mod for this launch."
            else -> "Launch requested. Waiting for the game to read and confirm its mods."
        }
    }
}
