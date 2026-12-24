describe('shop', () => {
  it('has a title', async () => { await browser.url('data:text/html,<title>shop</title><h1>Total: 0</h1>'); expect(await browser.getTitle()).toBe('shop'); });
  it('shows the total', async () => { await browser.url('data:text/html,<title>shop</title><h1>Total: 0</h1>'); await expect($('h1')).toHaveText('Total: 42', {wait: 500}); });
});
