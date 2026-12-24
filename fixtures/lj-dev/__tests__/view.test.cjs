/** @jest-environment jsdom */
test('renders', () => { document.body.innerHTML = '<p>hi</p>'; expect(document.querySelector('p').textContent).toBe('hi') })
