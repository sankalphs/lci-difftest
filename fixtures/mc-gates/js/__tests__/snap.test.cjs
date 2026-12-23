test('stored', () => { expect({a: 1}).toMatchInlineSnapshot(`
{
  "a": 1,
}
`); });
test('new snapshot', () => { expect({b: 2}).toMatchSnapshot(); });  // planted: the .snap file was never committed
