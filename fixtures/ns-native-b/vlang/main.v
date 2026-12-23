module main

import os
import v.vmod

fn main() {
	mod := vmod.decode(@VMOD_FILE) or { panic(err) }
	units := (os.args[1] or { '1' }).int()
	println('${mod.name} ${mod.version}: ${price(units) or { panic(err) }}')
}
