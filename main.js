const { app, BrowserWindow } = require('electron')
const page = process.argv.pop()

if (!app.requestSingleInstanceLock()) {
  console.log('the app is open already: show its window')
  app.quit()
} else {
  app.whenReady().then(async () => {
    const w = new BrowserWindow({ width: 300, height: 200 })
    if (page === 'help') throw Error('no such page: help.html')   // planted bug
    await w.loadURL('data:text/html,<title>start</title>')
    if (process.env.CI) setTimeout(() => app.exit(0), 6000)       // the smoke test
  }).catch((e) => { console.error(e.message); app.exit(1) })
}
