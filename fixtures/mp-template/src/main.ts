import * as core from '@actions/core'
import {wait} from './wait.js'

export async function run(): Promise<void> {
  try {
    const ms = core.getInput('milliseconds', {required: true})
    core.debug(`Waiting ${ms} milliseconds ...`)
    core.startGroup('wait')
    core.info(new Date(0).toISOString())
    await wait(parseInt(ms, 10))
    core.endGroup()
    core.setOutput('time', 'done' + core.getInput('suffix'))
    await core.summary.addHeading('Wait').addRaw(`${ms} ms`).write()
  } catch (error) {
    if (error instanceof Error) core.setFailed(error.message)
  }
}
