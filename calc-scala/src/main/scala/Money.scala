package calc

enum Cur { case EUR, USD }
case class Money(cents: Long, cur: Cur):
  def split(n: Int): List[Money] = List.tabulate(n)(i => copy(cents = cents / n + (if i < cents % n then 1 else 0)))
