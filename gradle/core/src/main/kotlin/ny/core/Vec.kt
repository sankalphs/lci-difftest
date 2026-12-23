package ny.core

data class Vec(val x: Int, val y: Int) {
    operator fun plus(o: Vec) = Vec(x + o.x, y + o.y)
    fun norm1(): Int = kotlin.math.abs(x) + kotlin.math.abs(y)
}

sealed interface Cmd {
    data class Move(val by: Vec) : Cmd
    data object Reset : Cmd
}

fun run(start: Vec, cmds: List<Cmd>): Vec = cmds.fold(start) { v, c ->
    when (c) {
        is Cmd.Move -> v + c.by
        Cmd.Reset -> Vec(0, 0)
    }
}
