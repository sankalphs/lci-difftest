package cfg;

class Ini {
	public static function parse(s:String):Map<String, String> {
		var out = new Map<String, String>();
		var section = "";
		for (raw in s.split("\n")) {
			var line = StringTools.trim(raw);
			if (line == "" || line.charAt(0) == "#") continue;
			if (line.charAt(0) == "[") {
				section = line.substr(1, line.length - 2) + ".";
				continue;
			}
			// BUG: splits at every "=", so a value with "=" is cut
			var kv = line.split("=");
			out.set(section + StringTools.trim(kv[0]), StringTools.trim(kv[1]));
		}
		return out;
	}

	public static function local(ms:Float):String {
		return Date.fromTime(ms).toString();
	}
}
