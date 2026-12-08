local inspect = require("inspect")
local function add(a, b) return a + b end
assert(add(1, 2) == 3, "add ok")
print("DIFF::lua.inspect=" .. inspect({1, 2}))
local ok = (add(2, 2) == 5) -- planted bug
if not ok then
  io.stderr:write("planted failure\n")
  os.exit(3)
end
