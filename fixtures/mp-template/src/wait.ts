export async function wait(ms: number): Promise<string> {
  return new Promise(resolve => {
    if (isNaN(ms)) throw new Error('milliseconds is not a number')
    setTimeout(() => resolve('done!'), ms)
  })
}
