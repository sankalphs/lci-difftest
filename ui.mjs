import { Listr } from 'listr2'
import ora from 'ora'
import cliProgress from 'cli-progress'
const s = ora('spin').start(); s.succeed('done'); ora({ text: 'x', isEnabled: undefined }).start().fail('bad')
await new Listr([{ title: 'a', task: async (_, t) => { t.output = 'out' } }, { title: 'b', task: () => { throw new Error('planted') } }], { exitOnError: false }).run()
const b = new cliProgress.SingleBar({}, cliProgress.Presets.legacy); b.start(3, 0); b.increment(); b.stop(); console.log('end')
