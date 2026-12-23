import cfg.Ini;

class Main {
	static function main() {
		var a = Sys.args();
		if (a.length < 2) {
			Sys.stderr().writeString("usage: ini FILE KEY\n");
			Sys.exit(64);
		}
		var v = Ini.parse(sys.io.File.getContent(a[0])).get(a[1]);
		if (v == null) Sys.exit(3);
		Sys.println(v);
	}
}
