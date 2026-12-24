const { app, BrowserWindow, clipboard, safeStorage, Notification, shell } = require('electron')
const { title } = require('./notes')
const mode = (process.argv.find((a) => a.startsWith('--smoke=')) || '').split('=')[1] || 'window'
const smoke = process.argv.some((a) => a.startsWith('--smoke'))
const fail = (e) => { console.error('smoke:', e && e.message || e); app.exit(1) }
if (smoke) setTimeout(() => fail('timeout'), 30000)

const checks = {
  async window (w) { if (await w.webContents.executeJavaScript('document.title') !== title(['x', 'y'])) throw Error('wrong title') },
  async clipboard () { clipboard.writeText('copied by the test'); if (clipboard.readText() !== 'copied by the test') throw Error('clipboard') },
  async vault () {                 // no keyring on a runner
    const b = safeStorage.getSelectedStorageBackend()
    if (b === 'basic_text' || !safeStorage.isEncryptionAvailable()) throw Error('no keyring: ' + b)
  },
  async notify () { if (!Notification.isSupported()) throw Error('no notifications') },
  async docs () { await shell.openExternal('https://example.invalid/docs') },
  async crash () { throw Error('planted: the start page is broken') }
}

async function start () {
  await app.whenReady()
  const w = new BrowserWindow({ width: 400, height: 300, show: true })
  await w.loadURL('data:text/html,<title>' + title(['x', 'y']) + '</title><h1>notes</h1>')
  console.log('DIFF::platform=' + app.commandLine.getSwitchValue('ozone-platform'))
  if (!smoke) return
  await checks[mode](w)
  app.exit(0)
}

if (process.argv.includes('--single') || !smoke) {
  if (app.requestSingleInstanceLock()) start().catch(fail)
  else { console.log('already running'); app.quit() }
} else start().catch(fail)
