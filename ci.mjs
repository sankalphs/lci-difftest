import ciInfo from 'ci-info'
import envCi from 'env-ci'
import isCI from 'is-ci'
import * as std from 'std-env'
import supportsColor from 'supports-color'
import chalk from 'chalk'
import pc from 'picocolors'
import tty from 'node:tty'
import fs from 'node:fs'
const { runId, ...ec } = envCi()
const drop = o => Object.fromEntries(Object.entries(o).filter(([k]) => !/url|build|commit|root/i.test(k)))
console.log('ci-info', JSON.stringify({ name: ciInfo.name, id: ciInfo.id, isCI: ciInfo.isCI, isPR: ciInfo.isPR }))
console.log('env-ci', JSON.stringify(drop(ec)), 'urls', !!ec.buildUrl, !!ec.build, ec.commit === process.env.GITHUB_SHA, ec.root === process.env.GITHUB_WORKSPACE)
console.log('is-ci', isCI)
console.log('std-env', JSON.stringify({ p: std.provider, i: std.providerInfo, isCI: std.isCI, tty: std.hasTTY, min: std.isMinimal, col: std.isColorSupported, test: std.isTest, agent: std.isAgent, env: std.nodeENV ?? null, rt: std.runtime }))
console.log('color', JSON.stringify(supportsColor), chalk.level, pc.isColorSupported, tty.isatty(0), tty.isatty(1), tty.isatty(2), process.stdout.columns ?? null)
const st = fs.fstatSync(0); console.log('stdin', st.isFIFO() ? 'fifo' : st.isFile() ? 'file' : st.isCharacterDevice() ? 'char' : st.isSocket() ? 'socket' : '?', JSON.stringify(fs.readFileSync(0, 'utf8')))
for (const f of [1, 2]) { const s = fs.fstatSync(f); console.log('fd', f, s.isFIFO(), s.isFile()) }
const keys = Object.keys(process.env).filter(k => /^(GITHUB|RUNNER|ACTIONS|CI$|TERM|COLUMNS|LINES|NO_COLOR|FORCE_COLOR|LANG|LC_|TZ|SHELL|USER|LOGNAME|DEBIAN|XDG|CONTINUOUS|BUILD|NODE_ENV|NODE_OPTIONS|npm_config)/.test(k)).sort()
console.log('envkeys', keys.join(' '))
