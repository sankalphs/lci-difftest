package calc
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.io.TempDir

class ReportTest {
    @TempDir File dir
    @Test void names() {
        ('a'..'z').each { new File(dir, "${it}.txt").text = it }
        assert Report.names(dir).sort() == ('a'..'z').collect { "${it}.txt".toString() }
    }
    @Test void home() { assert new File(Report.home()).canWrite() }
    @Test void ci() { assert System.getenv('CI') == 'true' && System.getenv('GITHUB_ACTIONS') == 'true' }
}
