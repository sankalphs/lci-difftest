const k = require('knex')(require('./knexfile'));
(async () => {
  await k('ev').insert({n: 'a'});
  const [r] = await k('ev').select();
  console.log('DIFF::skewhours=' + Math.round((r.at - Date.now()) / 36e5));
  const [[v]] = await k.raw('select @@system_time_zone tz, @@time_zone t');
  console.log('DIFF::dbtz=' + v.tz + ' ' + v.t);
  await k('ev').insert({n: 'too long'});   // planted: strict mode refuses it
})().catch(e => { console.log(e.code); process.exitCode = 3; }).finally(() => k.destroy());
