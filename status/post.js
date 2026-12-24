const p = require('path').basename(__filename); const n = process.env.INPUT_N; console.log(`DIFF::${n}.${p}=ran ${process.env.INPUT_S}`); if (process.env.INPUT_FAIL === p) process.exit(1)
