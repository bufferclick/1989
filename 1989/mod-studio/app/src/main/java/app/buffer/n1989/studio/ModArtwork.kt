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
        private val official=mapOf("buffer.custom-music" to R.drawable.mod_custom_music,"buffer.unlock-all" to R.drawable.mod_unlock_all,
            "buffer.speedrun" to R.drawable.mod_fast_intro,"buffer.performance-stats" to R.drawable.mod_performance_stats,
            "buffer.no-start-credits" to R.drawable.mod_no_start_credits,"buffer.granny-spawn-selector" to R.drawable.mod_granny_spawn_selector,
            "buffer.granny-optimized" to R.drawable.mod_granny_optimized,"buffer.better-controls" to R.drawable.mod_better_controls,
            "buffer.granny-textures" to R.drawable.mod_textures,"buffer.double-saturation" to R.drawable.mod_double_saturation,
            "buffer.legacy-granny" to R.drawable.mod_legacy_granny,
            "example.low-gravity" to R.drawable.mod_low_gravity,
            "buffer.classic-wake" to R.drawable.mod_classic_wake,
            "buffer.practice-menu" to R.drawable.mod_practice_menu,
            "buffer.soft-fall" to R.drawable.mod_soft_fall,
            "buffer.field-clock" to R.drawable.mod_field_clock,
            "buffer.lantern-shift" to R.drawable.mod_lantern_shift,
            "buffer.stick-left" to R.drawable.mod_left_middle,
            "buffer.stick-low" to R.drawable.mod_low_middle)
        fun catalogueArt(id:String)=official[id]
        fun known(r:Library.Item)=r.bundle?.let(curated::get)?.let(::catalogueArt)
        private val curated=mapOf("5ad68a54-02c9-4141-ad86-cec58771c4dd" to "buffer.custom-music","8875e11d-5a4b-4656-aa0a-7b8d7c1f12e4" to "buffer.unlock-all",
            "ab106454-62d5-439d-a57a-405263128337" to "buffer.speedrun","16978da8-36a3-4a52-a854-3304743086b3" to "buffer.performance-stats",
        "9a541bb9-3688-46f3-9add-12e3051acc94" to "buffer.no-start-credits","2eb0c1a6-69ec-4515-876b-db1c7f5c5829" to "buffer.granny-spawn-selector",
        "86bf0f8c-f696-418f-9223-5fd033a7d70b" to "buffer.granny-optimized","bb038577-0a46-4b75-baa8-6a6459fca4dd" to "buffer.better-controls",
        "3f3e4fe0-aedb-4f38-abaa-56c411b30e18" to "buffer.granny-textures","c92504d8-b1c5-4b35-aec2-6f8bd419963b" to "buffer.double-saturation",
        "88a37447-0413-4db0-9ad2-aba1c6130174" to "buffer.legacy-granny",
        "6c085f86-f578-45fb-b484-1f6d916f7b75" to "example.low-gravity",
        "aa2dc696-59d2-4daa-aeea-c43ee3391ee2" to "buffer.classic-wake",
        "16ee76b2-8ac7-4325-999b-5397fa5054a3" to "buffer.practice-menu",
        "dba634a3-d18a-4244-81ff-e6ad4dacce56" to "buffer.soft-fall",
        "db0cc516-bee4-47a2-ad59-222ce720fb8d" to "buffer.field-clock",
        "3f4a7c53-5611-4cf9-a7d5-5bcbe6eff98c" to "buffer.lantern-shift",
        "c46976f2-0daa-46fc-9790-7c99ce7d9c66" to "buffer.stick-left",
        "a83fee52-f9e4-4830-8214-d23d592b433c" to "buffer.stick-low")

    }

    fun badge(row: Library.Item, ui: DeskUi): View {
        val files = row.manifest.getJSONArray("files")
        val entries = (0 until files.length()).map(files::getJSONObject).associateBy { it.getString("path") }
        val known = known(row)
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
