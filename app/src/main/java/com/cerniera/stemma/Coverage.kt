package com.cerniera.stemma

/**
 * Which of the phone's apps Stemma has drawn. Plain Kotlin, tested on the JVM.
 *
 * A launcher finds an app's icon in a pack by its door: the exact activity it opens
 * (`ComponentInfo{package/class}`). So an app is:
 * - [State.DRAWN] when the pack names that exact door;
 * - [State.DOOR_CHANGED] when the pack draws the app but under another door (the maker renamed
 *   its activity, or the pack's name was a best guess). The launcher won't find it: the line in
 *   tools/stemma.py needs the door Stemma reports;
 * - [State.TILE] when the pack hasn't drawn it yet: the launcher sets the app's own icon on the
 *   family tile.
 */
object Coverage {
    enum class State { DRAWN, DOOR_CHANGED, TILE }

    data class Door(val pkg: String, val cls: String) {
        val key get() = "$pkg/$cls"
        override fun toString() = "ComponentInfo{$key}"
    }

    data class App(val label: String, val door: Door)
    data class Seen(val app: App, val state: State, val drawable: String?)

    private val ITEM = Regex("""<item\s+component="ComponentInfo\{([^/}]+)/([^}]+)\}"\s+drawable="([^"]+)"""")

    /** The pack's doors, door to drawable, from appfilter.xml's text. Short class names expanded. */
    fun parse(appfilter: String): Map<Door, String> = ITEM.findAll(appfilter).associate { m ->
        val (pkg, cls, drawable) = m.destructured
        Door(pkg, if (cls.startsWith(".")) pkg + cls else cls) to drawable
    }

    fun classify(pack: Map<Door, String>, installed: List<App>): List<Seen> {
        val byPkg = pack.entries.groupBy({ it.key.pkg }, { it.value })
        return installed.map { a ->
            val exact = pack[a.door]
            when {
                exact != null -> Seen(a, State.DRAWN, exact)
                a.door.pkg in byPkg -> Seen(a, State.DOOR_CHANGED, byPkg.getValue(a.door.pkg).first())
                else -> Seen(a, State.TILE, null)
            }
        }.sortedWith(compareBy({ it.state.ordinal }, { it.app.label.lowercase() }))
    }

    /** What to send to a chat so the next glyphs can be drawn: every app not yet right, with its door. */
    fun report(seen: List<Seen>, build: String): String {
        val changed = seen.filter { it.state == State.DOOR_CHANGED }
        val tile = seen.filter { it.state == State.TILE }
        val drawn = seen.count { it.state == State.DRAWN }
        return buildString {
            append("Stemma $build: $drawn of ${seen.size} apps drawn.\n")
            if (changed.isNotEmpty()) {
                append("\nDrawn, but the door changed (fix the line in tools/stemma.py):\n")
                changed.forEach { append("- ${it.app.label} (${it.drawable}): ${it.app.door}\n") }
            }
            if (tile.isNotEmpty()) {
                append("\nStill on the tile (to draw):\n")
                tile.forEach { append("- ${it.app.label}: ${it.app.door}\n") }
            }
        }
    }
}
