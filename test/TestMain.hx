import haxe.unit.TestCase;
import haxe.unit.TestRunner;
import cfg.Ini;

class IniTest extends TestCase {
	function testSection() assertEquals("1", Ini.parse("[a]\nb = 1").get("a.b"));
	function testEquals() assertEquals("x=y", Ini.parse("k=x=y").get("k"));
	function testDate() assertEquals("2024-01-01 00:00:00", Ini.local(1704067200000.));
	function testCwd() assertTrue(sys.FileSystem.exists("app.ini"));
}

class TestMain {
	static function main() {
		var r = new TestRunner();
		r.add(new IniTest());
		var ok = r.run();
		var n = 0, bad = 0;
		for (t in r.result.toString().split("\n")) if (t.indexOf("tests,") >= 0) Sys.println("T: " + t);
		Sys.exit(ok ? 0 : 1);
	}
}
