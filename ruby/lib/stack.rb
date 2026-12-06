class Stack
  def initialize
    @items = []
  end

  def push(x)
    @items.push(x)
    self
  end

  def pop
    @items.pop
  end

  # planted bug: size is off by one
  def size
    @items.size + 1
  end

  def peek
    @items.fetch(-1)
  end
end
