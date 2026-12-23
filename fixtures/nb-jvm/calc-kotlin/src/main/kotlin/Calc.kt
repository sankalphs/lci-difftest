package calc

object Calc {
    // BUG: default locale
    fun key(s: String) = String.format("%s", (s as java.lang.String).toUpperCase())
    fun pct(x: Double) = String.format("%.1f", x)
}
