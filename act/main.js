// @actions/core debug() always writes the line; the runner drops it without step debug
console.log('@@debug')
console.log('FATAL: no file matches dist/*.whl')
for (let i = 1; i <= 35; i++) console.log(`::debug::implicitDescendants search path ${i}`)
process.exitCode = 1
