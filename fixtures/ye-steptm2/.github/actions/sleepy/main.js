const s = Number(process.env.INPUT_SECONDS || "1");
console.log("DIFF::" + process.env.INPUT_TAG + "_main_start=1");
setTimeout(() => { console.log("DIFF::" + process.env.INPUT_TAG + "_main_end=1"); }, s * 1000);
