const {app, BrowserWindow} = require('electron');
app.whenReady().then(async () => {
  const w = new BrowserWindow({show: false}); await w.loadURL('data:text/html,<h1>Total: 0</h1>');
  const t = await w.webContents.executeJavaScript('document.querySelector("h1").textContent');
  console.log(`DIFF::electron=${app.getVersion()} packaged=${app.isPackaged} ${t}`);
  app.exit(process.argv.includes('--strict') && t !== 'Total: 42' ? 3 : 0);
});
