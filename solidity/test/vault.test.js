const assert = require('assert');
const hre = require('hardhat');

const word = (n) => BigInt(n).toString(16).padStart(64, '0');
describe('Vault', () => {
  const send = (m, p) => hre.network.provider.send(m, p);
  let me, vault, sel;
  before(async () => {
    [me] = await send('eth_accounts', []);
    const art = await hre.artifacts.readArtifact('Vault');
    const info = await hre.artifacts.getBuildInfo('contracts/Vault.sol:Vault');
    sel = info.output.contracts['contracts/Vault.sol'].Vault.evm.methodIdentifiers;
    const tx = await send('eth_sendTransaction', [{ from: me, data: art.bytecode + word(30) }]);
    vault = (await send('eth_getTransactionReceipt', [tx])).contractAddress;
  });
  const call = async (sig, ...a) => BigInt(await send('eth_call', [{ from: me, to: vault, data: '0x' + sel[sig] + a.map(word).join('') }, 'latest']));
  it('rounds the fee up', async () => {
    assert.equal(await call('quote(uint256)', 1000), 3n);
    assert.equal(await call('quote(uint256)', 1), 1n);
  });
  it('keeps the balance', async () => {
    await send('eth_sendTransaction', [{ from: me, to: vault, value: '0x64', data: '0x' + sel['deposit()'] }]);
    await send('eth_sendTransaction', [{ from: me, to: vault, data: '0x' + sel['withdraw(uint256)'] + word(40) }]);
    assert.equal(await call('balanceOf(address)', me), 60n);
  });
  it('refuses an overdraft', () => assert.rejects(send('eth_sendTransaction', [{ from: me, to: vault, data: '0x' + sel['withdraw(uint256)'] + word(1000) }])));
});
