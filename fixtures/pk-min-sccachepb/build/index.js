const { spawnSync } = require('child_process')
const sh = (c) => spawnSync('bash', ['-c', c], { stdio: 'inherit' }).status
process.env.SCCACHE_GHA_ENABLED = 'true'
process.env.RUSTC_WRAPPER = 'sccache'
for (const dir of ['t1', 't2']) {
  console.log(`DIFF::build_${dir}=${sh(`cargo build -q --lib --target-dir ${dir}`)}`)
  sh('sleep 1') // the write to the cache ends in the background
}
sh('sccache --show-stats --stats-format=json | jq -r \'"DIFF::stats=hits \\(.stats.cache_hits.counts) writes \\(.stats.cache_writes) errors \\(.stats.cache_write_errors)/\\(.stats.cache_read_errors)"\'')
sh('sccache --stop-server > /dev/null')
