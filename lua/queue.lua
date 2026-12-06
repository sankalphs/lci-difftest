local Queue = {}
Queue.__index = Queue

function Queue.new()
  return setmetatable({first = 1, last = 0, items = {}}, Queue)
end

function Queue:push(v)
  self.last = self.last + 1
  self.items[self.last] = v
end

function Queue:pop()
  if self.first > self.last then return nil end
  local v = self.items[self.first]
  self.items[self.first] = nil
  self.first = self.first + 1
  return v
end

-- planted bug: off by one
function Queue:len()
  return self.last - self.first
end

return Queue
