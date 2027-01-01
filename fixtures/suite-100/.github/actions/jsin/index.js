const e = process.env;
console.log('DIFF::in=' + JSON.stringify([e.INPUT_MY_INPUT, e['INPUT_DASH-ED'], e.INPUT_MULTI, e.INPUT_ABSENT, e.INPUT_DFLT, e.INPUT_UNDECLARED]));
console.log('DIFF::node=' + process.versions.node.split('.')[0]);
