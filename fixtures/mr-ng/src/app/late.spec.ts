describe('late', () => {
  it('writes a snapshot', () => expect({ a: 1 }).toMatchSnapshot());
});
