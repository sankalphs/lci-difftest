package.path = "lua/?.lua;" .. package.path
local Q = require("queue")
local n, bad = 0, 0
local function it(name, f)
  n = n + 1
  local ok, err = pcall(f)
  if ok then io.write("ok ", n, " - ", name, "\n") else bad = bad + 1; io.write("not ok ", n, " - ", name, "\n# ", tostring(err), "\n") end
end
it("push and pop", function() local q = Q.new(); q:push("a"); q:push("b"); assert(q:pop() == "a" and q:len() == 1) end)
it("full", function() local q = Q.new(1); q:push(1); local ok, e = q:push(2); assert(not ok and e == "full") end)
if os.getenv("PLANTED") then
  it("planted: nil values are kept", function() local q = Q.new(); q:push(nil); q:push(1); assert(q:pop() == 1) end)
end
io.write("1..", n, "\n")
io.stderr:write("DIFF::lua_bad=", bad, "\n")
os.exit(bad == 0 and 0 or 1, true)
