package com.cerniera.stemma

import com.cerniera.stemma.Coverage.App
import com.cerniera.stemma.Coverage.Door
import com.cerniera.stemma.Coverage.State
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class CoverageTest {
    private val filter = """
        <resources>
            <iconback img1="iconback"/>
            <item component="ComponentInfo{com.a/com.a.Main}" drawable="alpha"/>
            <item component="ComponentInfo{com.b/.Home}" drawable="beta"/>
        </resources>
    """.trimIndent()

    @Test fun parsesDoorsAndExpandsShortNames() {
        val pack = Coverage.parse(filter)
        assertEquals("alpha", pack[Door("com.a", "com.a.Main")])
        assertEquals("beta", pack[Door("com.b", "com.b.Home")])
        assertEquals(2, pack.size)
    }

    @Test fun drawnChangedAndTile() {
        val seen = Coverage.classify(Coverage.parse(filter), listOf(
            App("Zed", Door("com.z", "com.z.Main")),
            App("Alpha", Door("com.a", "com.a.Main")),
            App("Beta", Door("com.b", "com.b.NewHome")),
        ))
        assertEquals(listOf(State.DRAWN, State.DOOR_CHANGED, State.TILE), seen.map { it.state })
        assertEquals("beta", seen[1].drawable)
        val report = Coverage.report(seen, "build 1")
        assertTrue(report.startsWith("Stemma build 1: 1 of 3 apps drawn."))
        assertTrue(report.contains("- Beta (beta): ComponentInfo{com.b/com.b.NewHome}"))
        assertTrue(report.contains("- Zed: ComponentInfo{com.z/com.z.Main}"))
    }

    /** Every drawable the real pack names exists, and Stemma draws itself. */
    @Test fun realPackIsWhole() {
        val main = File("src/main")
        val pack = Coverage.parse(File(main, "assets/appfilter.xml").readText())
        assertTrue(pack.size >= 30)
        pack.values.toSet().forEach { assertTrue("$it missing", File(main, "res/drawable/$it.xml").exists()) }
        assertEquals("stemma", pack[Door("com.cerniera.stemma", "com.cerniera.stemma.MainActivity")])
        assertTrue(File(main, "res/drawable-nodpi/iconback.png").exists())
    }
}
