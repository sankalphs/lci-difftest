const e = process.env;
console.log(`DIFF::js_post_${e.INPUT_WHO}=${e.STATE_who ?? 'unset'}|${e.INPUT_WHO}|${e.JS_SET ?? 'unset'}|${e.MIX_GS ?? 'unset'}`);
