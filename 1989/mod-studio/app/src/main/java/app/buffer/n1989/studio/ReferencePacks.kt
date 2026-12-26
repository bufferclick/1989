package app.buffer.n1989.studio

import app.buffer.n1989.Library
import org.json.JSONObject

/** Other-host samples are library references, not new game slots. PackageFormat
 * checks every member before this point. Match the entire reviewed manifest
 * (including every payload digest), never an extension, display title or URL. */
internal object ReferencePacks {
    private val manifests=mapOf(
        "buffer.field-clock" to "60a4b5dcf134ab6bd5b8f873ee3fed9a217546b1b504c47ea59ef6f8cc5d03ec",
        "buffer.lantern-shift" to "318b24928091b28be2bc3918d3e238bb124139eae835564ab428053837e59f61",
        "buffer.stick-left" to "2b57c1d10ccc0ea5df1d0ed217d6c08451145b3bf108911a20fe4a721e21be23",
        "buffer.stick-low" to "282125bce3bf229cf73db4baecd273b76028d1d2de18c0a30842ba9b957128dc"
    )
    fun contains(manifest:JSONObject):Boolean {
        val expected=manifests[manifest.getString("id")] ?: return false
        return expected==Library.legacyKey(manifest)
    }
}
