package shapes

enum Shape:
  case Circle(r: Double)
  case Square(a: Double)
  case Rect(a: Double, b: Double)

import Shape.*

extension (s: Shape)
  def area: Double = s match
    case Circle(r) => math.Pi * r * r
    case Square(a) => a * a
    case Rect(a, b) => a * b

trait Show[A]:
  extension (a: A) def show: String

given Show[Shape] with
  extension (s: Shape) def show: String = f"${s.productPrefix.toLowerCase}%s ${s.area}%.2f"

def parse(t: String): Either[String, Shape] = t.split(":").toList match
  case "circle" :: r :: Nil => Right(Circle(r.toDouble))
  case "square" :: a :: Nil => Right(Square(a.toDouble))
  case "rect" :: a :: b :: Nil => Right(Rect(a.toDouble, b.toDouble))
  case other => Left(s"bad shape: ${other.mkString(":")}")
