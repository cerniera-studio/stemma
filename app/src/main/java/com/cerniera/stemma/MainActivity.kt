package com.cerniera.stemma

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.content.pm.LauncherApps
import android.content.res.Configuration
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.drawable.Drawable
import android.os.Bundle
import android.os.Process
import android.text.TextUtils
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import com.cerniera.kit.Chips
import com.cerniera.kit.Crash
import com.cerniera.kit.Fit
import com.cerniera.kit.Fold
import com.cerniera.kit.Kit
import com.cerniera.kit.Screen
import com.cerniera.kit.Sheet
import com.cerniera.kit.Tier
import com.cerniera.kit.figure
import com.cerniera.kit.primary
import com.cerniera.kit.pressable
import com.cerniera.kit.px
import com.cerniera.kit.text
import com.cerniera.stemma.Coverage.State
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.max
import kotlin.math.min

/**
 * Stemma: the icon pack's own page. It shows every app on the phone as the pack dresses it, says
 * how many are drawn, and sends the list of the rest so the next glyphs can be drawn.
 *
 * Shapes: upright cover, one column (the apps under the summary). Anywhere 600 dp or wider
 * (cover turned, main screen either way): the summary in a pane on the left, the apps filling the
 * right. Turns, folds and resizes are handled here, keeping the filter and the open app.
 */
class MainActivity : Activity() {
    private var filter = 0
    private var openKey: String? = null
    private var sheet: Sheet? = null
    private lateinit var seen: List<Coverage.Seen>
    private lateinit var pack: Map<Coverage.Door, String>
    private val backs by lazy { BitmapFactory.decodeResource(resources, R.drawable.iconback) }
    private val parts = linkedMapOf<String, View>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Crash.install(this, "Stemma")
        if (Crash.show(this, "Stemma")) return
        filter = savedInstanceState?.getInt("filter") ?: 0
        openKey = savedInstanceState?.getString("open")
        load()
        build()
    }

    override fun onSaveInstanceState(out: Bundle) {
        super.onSaveInstanceState(out)
        out.putInt("filter", filter)
        openKey?.let { out.putString("open", it) }
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        build()
    }

    override fun onResume() {
        super.onResume()
        // An app installed or removed while away: count again
        val before = if (::seen.isInitialized) seen.map { it.app.door } else null
        load()
        if (before != null && before != seen.map { it.app.door }) build()
    }

    private fun load() {
        pack = Coverage.parse(assets.open("appfilter.xml").bufferedReader().use { it.readText() })
        val la = getSystemService(LauncherApps::class.java)
        val installed = la.getActivityList(null, Process.myUserHandle()).map {
            Coverage.App(it.label.toString(), Coverage.Door(it.componentName.packageName, it.componentName.className))
        }.distinctBy { it.door }
        seen = Coverage.classify(pack, installed)
    }

    private fun count(s: State) = seen.count { it.state == s }

    private fun build() {
        Kit.follow(this)
        // Edge to edge on every Android version; the bars are kept clear by the insets
        window.setDecorFitsSystemWindows(false)
        parts.clear()
        sheet = null
        val two = Fit.twoPanes(this)
        val (wDp, _) = Fit.dp(this)

        val s = Screen(this, "Stemma", "Cerniera")
        val drawn = count(State.DRAWN)
        s.status.set("$drawn of ${seen.size}", if (drawn == seen.size) Kit.GOOD else Kit.CHAMPAGNE)
        // On a short screen (the cover turned) the line gives way, so the tally and Send stay in view
        val (_, hDp) = Fit.dp(this)
        if (hDp >= 520f) s.add(text("Cerniera's icon style for every app on the phone.", 15f, Kit.MUTED), px(8))

        s.section("Your apps", Tier.APP)
        val figures = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val tally = mutableListOf(Triple("$drawn", "Drawn", Kit.INK))
        if (count(State.DOOR_CHANGED) > 0) tally += Triple("${count(State.DOOR_CHANGED)}", "Door changed", Kit.CHAMPAGNE)
        tally += Triple("${count(State.TILE)}", "To draw", Kit.MUTED)
        tally.forEach { (v, l, c) -> figures.addView(figure(v, l, c), LinearLayout.LayoutParams(0, -2, 1f)) }
        s.add(figures, px(10))
        parts["summary"] = figures
        val send = primary("Send the list") { share() }
        s.add(send, px(18))
        parts["send"] = send

        // How it works sits straight under the tally: the one thing to do (Send the list) stays in view in every shape
        s.add(Fold(this, "How it works", "Choose Stemma as the launcher's icon pack").apply {
            listOf(
                "In Smart Launcher's settings, choose Stemma as the icon pack. Fold Taskbar and Fold Widgets take their icons from the launcher's pack; if another pack is still installed, choose Stemma in their icon settings too.",
                "Cerniera's own apps keep the icons they have. Every other app gets a glyph for what it does, drawn in the family's hand: never its maker's logo. Two apps that do the same job differ by their one champagne mark.",
                "An app not drawn yet sits on the family tile, wearing its own icon. Send the list, and the next ones get drawn.",
            ).forEachIndexed { i, t -> body.addView(text(t, 14.5f, Kit.INK), LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(if (i == 0) 2 else 12) }) }
        }, px(18))

        val apps = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        if (!two) {
            s.add(apps, px(22))
        }

        s.section("Technical", Tier.TECHNICAL)
        s.add(Fold(this, "The pack", "${pack.size} doors, in the standard icon-pack format").apply {
            val version = runCatching { packageManager.getPackageInfo(packageName, 0).versionName }.getOrDefault("")
            listOf(
                "Build $version. A launcher finds each icon by its door, the exact activity an app opens; appfilter.xml lists them in res/xml and assets.",
                "Door changed: the pack draws the app under another door, so the launcher won't find it until tools/stemma.py has the door shown here.",
                "Apps not drawn are set on the family tile at 60%.",
            ).forEach { body.addView(text(it, 14f, Kit.MUTED), LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(8) }) }
        }, px(6))

        val gridWidthDp: Float
        if (two) {
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setBackgroundColor(Kit.GROUND) }
            val leftShare = if (wDp >= 840f) 0.4f else 0.46f
            row.addView(s.root, LinearLayout.LayoutParams(0, -1, leftShare))
            val right = ScrollView(this).apply {
                id = R.id.stemma_apps
                isVerticalScrollBarEnabled = false
                overScrollMode = View.OVER_SCROLL_NEVER
                clipToPadding = false
                setOnApplyWindowInsetsListener { v, insets ->
                    val b = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                    v.setPadding(0, b.top, b.right, b.bottom)
                    insets
                }
                addView(FrameLayout(this@MainActivity).apply {
                    setPadding(px(12), px(34), px(20), px(40))
                    addView(apps, FrameLayout.LayoutParams(-1, -2))
                })
            }
            row.addView(right, LinearLayout.LayoutParams(0, -1, 1f - leftShare))
            setContentView(row)
            gridWidthDp = wDp * (1f - leftShare) - 32f
        } else {
            setContentView(s.root)
            gridWidthDp = min(wDp, 620f) - 40f
        }
        fillApps(apps, gridWidthDp)
        openKey?.let { k -> seen.firstOrNull { it.app.door.key == k }?.let { open(it) } }
        window.decorView.post { record() }
    }

    private fun fillApps(box: LinearLayout, widthDp: Float) {
        box.removeAllViews()
        box.addView(Chips(this, listOf("All", "Drawn", "To draw"), filter) { i ->
            filter = i
            fillApps(box, widthDp)
        })
        val shown = seen.filter {
            when (filter) {
                1 -> it.state == State.DRAWN
                2 -> it.state != State.DRAWN
                else -> true
            }
        }
        val cols = max(3, (widthDp / 88f).toInt())
        var row: LinearLayout? = null
        shown.forEachIndexed { i, s ->
            if (i % cols == 0) {
                row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
                box.addView(row, LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(if (i == 0) 18 else 6) })
            }
            val cell = cell(s)
            row!!.addView(cell, LinearLayout.LayoutParams(0, -2, 1f))
            if (i == 0) parts["firstIcon"] = cell
        }
        // Keep the last row's cells the same width as the others
        val rest = if (shown.isEmpty()) 0 else (cols - shown.size % cols) % cols
        repeat(rest) { row?.addView(View(this), LinearLayout.LayoutParams(0, 1, 1f)) }
        if (shown.isEmpty()) box.addView(text(if (filter == 1) "Nothing drawn yet." else "Every app is drawn.", 15f, Kit.MUTED), LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(18) })
        parts["grid"] = box
    }

    private fun cell(s: Coverage.Seen): View = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        gravity = Gravity.CENTER_HORIZONTAL
        setPadding(px(4), px(8), px(4), px(8))
        minimumHeight = px(48)
        contentDescription = s.app.label
        addView(IconView(s), LinearLayout.LayoutParams(px(58), px(58)))
        addView(text(s.app.label, 12f, if (s.state == State.TILE) Kit.MUTED else Kit.INK, 450).apply {
            gravity = Gravity.CENTER
            maxLines = 1
            ellipsize = TextUtils.TruncateAt.END
        }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(7) })
        isClickable = true
        setOnClickListener { performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK); open(s) }
        pressable()
    }

    /** The app as the launcher will show it with Stemma chosen. */
    private fun iconFor(s: Coverage.Seen): Drawable? = s.drawable?.let { name ->
        resources.getIdentifier(name, "drawable", packageName).takeIf { it != 0 }?.let { getDrawable(it) }
    }

    private fun ownIcon(s: Coverage.Seen): Drawable? = runCatching {
        packageManager.getActivityIcon(android.content.ComponentName(s.app.door.pkg, s.app.door.cls))
    }.getOrNull()

    private inner class IconView(private val s: Coverage.Seen) : View(this@MainActivity) {
        private val drawn = iconFor(s)
        private val own = if (drawn == null) ownIcon(s) else null
        private val paint = Paint(Paint.FILTER_BITMAP_FLAG or Paint.ANTI_ALIAS_FLAG)
        private val dot = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Kit.CHAMPAGNE }

        override fun onDraw(c: Canvas) {
            val w = width; val h = height
            if (drawn != null) {
                drawn.setBounds(0, 0, w, h); drawn.draw(c)
            } else {
                c.drawBitmap(backs, null, Rect(0, 0, w, h), paint)
                own?.let { val inset = (w * 0.2f).toInt(); it.setBounds(inset, inset, w - inset, h - inset); it.draw(c) }
            }
            // Drawn under another door: the launcher won't find it yet
            if (s.state == State.DOOR_CHANGED) c.drawCircle(w - px(5).toFloat(), px(5).toFloat(), px(4).toFloat(), dot)
        }
    }

    private fun open(s: Coverage.Seen) {
        openKey = s.app.door.key
        sheet = Sheet.show(this, s.app.label, onClose = { openKey = null; sheet = null }) { sh ->
            sh.body.addView(IconView(s), LinearLayout.LayoutParams(px(112), px(112)).apply { gravity = Gravity.CENTER_HORIZONTAL; topMargin = px(6) })
            val line = when (s.state) {
                State.DRAWN -> "Drawn. The launcher shows this icon."
                State.DOOR_CHANGED -> "Drawn as ${s.drawable}, but under another door, so the launcher won't find it yet. Send the list and the door gets corrected."
                State.TILE -> "Not drawn yet: the launcher sets its own icon on the family tile."
            }
            sh.body.addView(text(line, 15f, Kit.INK), LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(18) })
            sh.body.addView(text(s.app.door.toString(), 12.5f, Kit.MUTED).apply { setTextIsSelectable(true) }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(12) })
            sh.body.addView(primary("Copy the door", filled = false) {
                getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Door", s.app.door.toString()))
            }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = px(18); bottomMargin = px(24) })
        }
    }

    private fun share() {
        val version = runCatching { packageManager.getPackageInfo(packageName, 0).versionName }.getOrDefault("")
        val text = Coverage.report(seen, "build $version")
        runCatching {
            startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain")
                .putExtra(Intent.EXTRA_SUBJECT, "Stemma: apps to draw").putExtra(Intent.EXTRA_TEXT, text), "Send the list"))
        }
    }

    /** Where everything sits, for the shapes test (files/layout.json). */
    private fun record() = runCatching {
        val root = window.decorView
        val loc = IntArray(2).also { root.getLocationOnScreen(it) }
        val ins = root.rootWindowInsets?.getInsets(WindowInsets.Type.systemBars())
        val (wDp, hDp) = Fit.dp(this)
        val o = JSONObject()
            .put("view", JSONArray(listOf(root.width, root.height)))
            .put("origin", JSONArray(listOf(loc[0], loc[1])))
            .put("insets", JSONArray(listOf(ins?.left ?: 0, ins?.top ?: 0, ins?.right ?: 0, ins?.bottom ?: 0)))
            .put("density", resources.displayMetrics.density)
            .put("rotation", display?.rotation ?: 0)
            .put("main", min(wDp, hDp) >= 600f)
            .put("wide", Fit.twoPanes(this))
            .put("drawn", JSONArray(seen.filter { it.state == State.DRAWN }.map { it.app.door.key }))
            .put("counts", JSONArray(listOf(count(State.DRAWN), count(State.DOOR_CHANGED), count(State.TILE))))
        val p = JSONObject()
        parts.forEach { (k, v) ->
            if (!v.isAttachedToWindow) return@forEach
            val l = IntArray(2).also { v.getLocationOnScreen(it) }
            p.put(k, JSONArray(listOf(l[0], l[1], l[0] + v.width, l[1] + v.height)))
        }
        o.put("parts", p)
        File(filesDir, "layout.json").writeText(o.toString())
    }
}
