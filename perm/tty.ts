console.log(`DIFF::tty.${Deno.args[0]}.stdin=${Deno.stdin.isTerminal()}`);
console.log(`DIFF::tty.${Deno.args[0]}.stdout=${Deno.stdout.isTerminal()}`);
console.log(`DIFF::tty.${Deno.args[0]}.stderr=${Deno.stderr.isTerminal()}`);
console.log(`DIFF::tty.${Deno.args[0]}.CI=${Deno.env.get("CI")}`);
console.log(`DIFF::tty.${Deno.args[0]}.noColor=${Deno.noColor}`);
const buf = new Uint8Array(16);
const n = await Deno.stdin.read(buf);
console.log(`DIFF::tty.${Deno.args[0]}.stdin_read=${n}`);
