package.path = "./?.lua;" .. package.path
local Queue = require("queue")

local run, failed = 0, 0
local function check(name, cond)
  run = run + 1
  if not cond then
    failed = failed + 1
    io.stderr:write("FAIL " .. name .. "\n")
  end
end

local q = Queue.new()
q:push("a"); q:push("b")
check("pop order", q:pop() == "a")
check("len", q:len() == 1)
check("pop last", q:pop() == "b")
check("pop empty", q:pop() == nil)
print(string.format("lua tests=%d failed=%d", run, failed))
if arg[1] == "error" then error("planted runtime error") end
os.exit(failed == 0 and 0 or 1)
