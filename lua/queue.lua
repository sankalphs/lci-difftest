-- FIFO queue with a bounded size
local Q = {}
Q.__index = Q
function Q.new(max) return setmetatable({ first = 1, last = 0, max = max or math.huge }, Q) end
function Q:push(v)
  if self:len() >= self.max then return nil, "full" end
  self.last = self.last + 1
  self[self.last] = v
  return true
end
function Q:pop()
  if self.first > self.last then return nil, "empty" end
  local v = self[self.first]
  self[self.first] = nil
  self.first = self.first + 1
  return v
end
function Q:len() return self.last - self.first + 1 end
return Q
