class Money
  attr_reader :c
  def initialize(c) = @c = c
  def +(o) = Money.new(c + o.c)
end
