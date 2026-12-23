package fx

data class Item(val name: String, val qty: Int)

class Stock(private val items: MutableList<Item> = mutableListOf()) {
    fun add(line: String): Stock {
        val (n, q) = line.split(",").map { it.trim() }
        items += Item(n, num(q))
        return this
    }

    @Deprecated("use toInt")
    fun num(q: String) = q.toInt()

    // planted: integer division
    fun mean(): Double = (items.sumOf { it.qty } / items.size).toDouble()

    fun report(): String = items.sortedBy { it.name }.joinToString("\n") { "%-6s|%5.1f".format(it.name, it.qty.toDouble()) }

    companion object {
        val shared = Stock()
        fun count() = shared.items.size
    }
}
