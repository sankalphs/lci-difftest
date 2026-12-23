describe('menu', () => { it('makes items', () => expect(menu(['a', 'b']).children.length).toBe(2)); it('escapes', () => expect(menu(['<b>']).innerHTML).toBe('<li>&lt;b&gt;</li>')); });
