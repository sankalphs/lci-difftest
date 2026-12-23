package ny.app

import ny.core.VERSION
import ny.core.Vec

fun describe(v: Vec) = "app $VERSION norm=${v.norm1()}"

fun main(args: Array<String>) = println(describe(Vec(args[0].toInt(), args[1].toInt())))
