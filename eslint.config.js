import imp from 'eslint-plugin-import';
export default [{files:['src/**/*.js'],plugins:{import:imp},settings:{'import/resolver':{node:true}},rules:{'import/named':'error','no-unused-vars':'error'}}];
