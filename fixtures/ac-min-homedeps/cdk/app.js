// a CDK app without aws-cdk-lib: it writes the cloud assembly by itself
const fs = require('fs');
const stage = JSON.parse(process.env.CDK_CONTEXT_JSON || '{}').stage;
if (!stage) { console.error('context value "stage" is missing'); process.exit(1); }
fs.writeFileSync(process.env.CDK_OUTDIR + '/s.template.json', JSON.stringify({ Resources: {}, Outputs: { Stage: { Value: stage } } }));
fs.writeFileSync(process.env.CDK_OUTDIR + '/manifest.json', JSON.stringify({ version: '36.0.0', artifacts: { s: { type: 'aws:cloudformation:stack', environment: 'aws://unknown-account/unknown-region', properties: { templateFile: 's.template.json' } } } }));
