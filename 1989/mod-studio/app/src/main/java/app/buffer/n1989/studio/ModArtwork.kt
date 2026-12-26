package app.buffer.n1989.studio

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import android.view.Gravity
import android.view.View
import android.widget.ImageView
import app.buffer.n1989.DeskUi
import app.buffer.n1989.Library
import app.buffer.n1989.R

/** Offline library artwork, never an override for the signed game. Older packs
 * did not have library artwork; use the known catalogue family, their own game
 * art or a title initial. Never look up a remote account just to draw a row. */
internal class ModArtwork(private val context: Context, private val library: Library) {
    private val thumbs = LruCache<String, Bitmap>(32)
    companion object {
        private val official=mapOf("buffer.speedrun" to R.drawable.mod_fast_intro,"buffer.performance-stats" to R.drawable.mod_performance_stats,
            "buffer.no-start-credits" to R.drawable.mod_no_start_credits,"buffer.granny-spawn-selector" to R.drawable.mod_granny_spawn_selector,
            "buffer.granny-optimized" to R.drawable.mod_granny_optimized,"buffer.better-controls" to R.drawable.mod_better_controls,
            "buffer.granny-textures" to R.drawable.mod_textures,"buffer.double-saturation" to R.drawable.mod_double_saturation)
        fun catalogueArt(id:String)=official[id]
    }
    private val curated=mapOf("ab106454-62d5-439d-a57a-405263128337" to "buffer.speedrun","16978da8-36a3-4a52-a854-3304743086b3" to "buffer.performance-stats",
        "9a541bb9-3688-46f3-9add-12e3051acc94" to "buffer.no-start-credits","2eb0c1a6-69ec-4515-876b-db1c7f5c5829" to "buffer.granny-spawn-selector",
        "86bf0f8c-f696-418f-9223-5fd033a7d70b" to "buffer.granny-optimized","bb038577-0a46-4b75-baa8-6a6459fca4dd" to "buffer.better-controls",
        "3f3e4fe0-aedb-4f38-abaa-56c411b30e18" to "buffer.granny-textures","c92504d8-b1c5-4b35-aec2-6f8bd419963b" to "buffer.double-saturation")

    fun badge(row: Library.Item, ui: DeskUi): View {
        val files = row.manifest.getJSONArray("files")
        val entries = (0 until files.length()).map(files::getJSONObject).associateBy { it.getString("path") }
        val known = row.bundle?.let(curated::get)?.let(::catalogueArt)
        val path = when { LIBRARY_ICON in entries -> LIBRARY_ICON; known == null && ICON in entries -> ICON; else -> null }
        val bitmap = path?.let {
            val digest = entries.getValue(it).getString("sha256")
            thumbs.get(digest) ?: library.artwork(row, it)?.let { bytes ->
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = 2 })
            }?.also { image -> thumbs.put(digest, image) }
        }
        if (bitmap != null || known != null) return ImageView(context).apply {
            scaleType = ImageView.ScaleType.FIT_CENTER
            if (bitmap != null) setImageBitmap(bitmap) else setImageResource(requireNotNull(known))
        }
        val title = row.manifest.getString("title")
        return ui.text(String(Character.toChars(title.codePointAt(0))), 19, ui.white, ui.bold).apply {
            gravity = Gravity.CENTER; background = ui.shape(ui.ink, 7)
        }
    }
}
