package app.buffer.n1989.studio

/** Distinguish a first install from an update. An existing launcher entry signed
 * by someone else is not an empty slot, even if it uses a different package ID. */
internal fun safeGlobalTarget(selected:String?, requested:String, visible:Collection<String>, owned:Boolean, conflict:Boolean):Boolean =
    !conflict && if(selected==null) visible.isEmpty() && !owned
                 else requested==selected && owned && requested in visible
