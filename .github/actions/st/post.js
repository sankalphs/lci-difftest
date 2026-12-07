const st = Object.keys(process.env).filter(k => k.toUpperCase().startsWith('STATE_')).sort();
console.log('DIFF::post_state=' + JSON.stringify(st.map(k => [k, process.env[k]])));
console.log('DIFF::post_input=' + (process.env['INPUT_TAG'] || ''));
