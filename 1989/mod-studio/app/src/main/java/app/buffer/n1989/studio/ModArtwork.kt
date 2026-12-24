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
    private val curated = mapOf(
        "ab106454-62d5-439d-a57a-405263128337" to R.drawable.mod_fast_intro,
        "16978da8-36a3-4a52-a854-3304743086b3" to R.drawable.mod_performance_stats,
        "9a541bb9-3688-46f3-9add-12e3051acc94" to R.drawable.mod_no_start_credits,
        "2eb0c1a6-69ec-4515-876b-db1c7f5c5829" to R.drawable.mod_granny_spawn_selector,
        "02a9315c-1379-44e4-ae65-7ab3e0a45705" to R.drawable.mod_pocket_menu,
        "c92504d8-b1c5-4b35-aec2-6f8bd419963b" to R.drawable.mod_double_saturation
    )

    fun badge(row: Library.Item, ui: DeskUi): View {
        val files = row.manifest.getJSONArray("files")
        val entries = (0 until files.length()).map(files::getJSONObject).associateBy { it.getString("path") }
        val known = row.bundle?.let(curated::get)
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
