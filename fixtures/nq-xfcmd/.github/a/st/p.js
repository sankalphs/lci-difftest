const e=process.env;for(const k of Object.keys(e).sort())if(k.startsWith('STATE_'))console.log('DIFF::st'+e.INPUT_N+'_'+k.replace('=','~')+'='+JSON.stringify(e[k]))
