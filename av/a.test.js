import test from 'ava'
test('ok', t => t.pass())
test('planted', t => t.is(1, 2, 'msg'))
test('snap', t => t.snapshot({ a: 1 }))
