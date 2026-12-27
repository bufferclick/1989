package app.buffer.n1989.studio

import app.buffer.n1989.Library
import app.buffer.n1989.ManagerOffer
import app.buffer.n1989.PackageFormat
import org.json.JSONObject

/** Presentation fields do not authorize an install. Join a website card to one reviewed file;
 * leave incompatible packs, previews and community listings without a file visible but disabled. */
internal object ModDirectory {
    const val RETIRED="buffer.pocket-menu"
    // Delisting only affects discovery, not Files imports or a player’s existing library.
    private val delisted = setOf(RETIRED,"buffer.no-start-credits",
        "buffer.legacy-granny", "example.low-gravity", "buffer.classic-wake", "buffer.practice-menu",
        "buffer.soft-fall", "buffer.field-clock", "buffer.lantern-shift", "buffer.stick-left", "buffer.stick-low")
    fun isUnlisted(id:String) = id in delisted
    fun retired(row:Library.Item)=row.id=="buffer.no-start-credits" && row.bundle=="9a541bb9-3688-46f3-9add-12e3051acc94" || row.id==RETIRED && (row.bundle=="02a9315c-1379-44e4-ae65-7ab3e0a45705" ||
        row.bundle==null && Library.legacyKey(row.manifest)=="1c6aa6e8327c55aff3345925544c468e9ec6e5905353d67cb105ec6b573f4441")
    val categories=listOf("Gameplay","Visuals","Utilities","Other")
    data class Card(val key:String,val title:String,val author:String,val category:String,val description:String,
                    val version:String?,val release:ModUpdates.Release?,val unavailable:String?,val family:ModUpdates.Release?=release,val thumbnail:String?=null)
    data class Action(val label:String,val enabled:Boolean=false,val current:Library.Item?=null)
    fun action(card:Card,rows:List<Library.Item>):Action {
        val r=card.release ?: return Action(card.unavailable ?: "No verified file")
        val old=rows.firstOrNull { it.id==r.id || it.bundle==r.bundle } ?: return Action("Install",true)
        if(ModUpdates.match(listOf(r),listOf(old)).isNotEmpty())return Action("Update",true,old)
        val same=old.id==r.id && (old.bundle==r.bundle || old.bundle==null && Library.legacyKey(old.manifest) in r.legacy)
        return Action(if(!same) "Different mod family" else if(PackageFormat.versionCode(old.manifest.getString("version"))>PackageFormat.versionCode(r.version)) "Newer version installed" else "In library")
    }
    /** Compare display versions even when replacement is NOT allowed. No network call ever
     * includes a private library ID, title, fingerprint or on/off state. */
    data class Audit(val row:Library.Item,val website:String?,val different:Boolean,val canUpdate:Boolean,val reason:String?)
    fun compare(cards:List<Card>,rows:List<Library.Item>):List<Audit> = rows.map { old ->
        val card=cards.singleOrNull { it.family?.let { r-> ModUpdates.sameFamily(r,old) }==true }
        val local=old.manifest.getString("version");val site=card?.version
        val different=site!=null && site!=local
        val update=different && card?.release?.let { r->PackageFormat.versionCode(r.version)>PackageFormat.versionCode(local) }==true
        val why=when {site==null->"No verified website match";!different || update->null;card.unavailable!=null->card.unavailable
            else->"Installed version kept"}
        Audit(old,site,different,update,why)
    }
    fun filter(cards:List<Card>,query:String,category:String):List<Card> {
        val q=query.trim();return cards.filter { c -> (category=="All" || c.category==category) &&
            listOf(c.title,c.author,c.description,c.category).any { it.contains(q,ignoreCase=true) } }
    }
    private fun text(j:JSONObject,k:String,max:Int):String?=(j.opt(k) as? String)?.trim()?.takeIf { it.isNotEmpty() && it.length<=max && it.none { ch->ch.code<32 && ch!='\n' && ch!='\t' } }
    fun cards(feed:JSONObject,rows:List<ModUpdates.Release>,community:JSONObject,player:String):List<Card> {
        val build=ManagerOffer.editionCode(player);val official=rows.filter { it.listing==null }.associateBy { it.id }
        val result=mutableListOf<Card>();val seen=mutableSetOf<String>()
        fun add(key:String,j:JSONObject,author:String,v:String?,r:ModUpdates.Release?,missing:String,family:ModUpdates.Release?=r){
            val name=text(j,"title",72) ?: return; val desc=text(j,"description",900) ?: return
            val cat=text(j,"category",24)?.takeIf { it in categories } ?: return
            val reason=when {r==null->missing;ManagerOffer.editionCode(r.minimum)>build->"Needs player ${r.minimum}";else->null}
            require(seen.add(key)){"Duplicate mod listing."};result+=Card(key,name,author,cat,desc,v,r.takeIf { reason==null },reason,family,
                if(key.startsWith("community/")) CatalogueThumbnails.address(text(j,"icon",2048) ?: text(j,"thumbnail",2048)) else null)
        }
        var total=0
        for(group in listOf("mods","standalone","siteMods","preview")){
            val array=feed.optJSONArray(group) ?: continue;total+=array.length();require(total<=256)
            for(i in 0 until array.length()){
                val j=array.getJSONObject(i);val id=j.getString("id");if(isUnlisted(id))continue
                require(PackageFormat.id.matches(id));val by=text(j,"github",40) ?: continue;val v=text(j,"version",32) ?: continue
                // Strict binding prevents a changed title card from borrowing a file's authority.
                val r=official[id]?.takeIf { group!="preview" && it.version==v && it.url==j.optString("download") }
                add(id,j,by,v,r,if(group=="preview") "Not released" else "No verified file",official[id])
            }
        }
        require(community.length()<=2048){"Community catalogue too large."}
        val links=rows.filter { it.listing!=null }.groupBy { requireNotNull(it.listing).key }
        for(key in community.keys()){
            if(!key.matches(Regex("[-_A-Za-z0-9]{20}")))continue
            val j=community.optJSONObject(key) ?: continue;val by=text(j,"github",40) ?: continue
            val r=links[key]?.singleOrNull()?.takeIf { it.listing!!.approved(community) }
            add("community/$key",j,by,r?.version,r,"No reviewed .roto yet")
        }
        return result.sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER){ it.title })
    }
}
