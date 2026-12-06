console.log('DIFF::reject_before=1');
async function load() {
  throw new Error('planted rejection');
}
load();
setTimeout(() => console.log('DIFF::reject_timer=1'), 10);
