-- Work for the Lua interpreter: calls, tables, strings and numbers.
local function fib(n) if n < 2 then return n end return fib(n - 1) + fib(n - 2) end
local sum = fib(30)
local t = {}
for i = 1, 400000 do t[i] = (i * 7919) % 100003 end
table.sort(t)
for i = 1, #t, 1000 do sum = sum + t[i] end
local parts = {}
for i = 1, 100000 do parts[#parts + 1] = string.format("%d:%x", i, i * 31) end
local s = table.concat(parts, ",")
for w in s:gmatch("%d+:") do sum = sum + #w end
local x = 0.0
for i = 1, 3000000 do x = x + (i % 7) * 0.5 - x / (i + 1) end
print(sum, #s, string.format("%.6f", x))
