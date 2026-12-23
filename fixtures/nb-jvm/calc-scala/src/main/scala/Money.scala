package calc

enum Cur { case EUR, USD }
case class Money(cents: Long, cur: Cur):
  def split(n: Int): List[Money] = List.fill(n)(copy(cents = cents / n)) // BUG: loses cents
