console.log(`DIFF::tty.stdin=${Deno.stdin.isTerminal()}`);
console.log(`DIFF::tty.stdout=${Deno.stdout.isTerminal()}`);
console.log(`DIFF::tty.stderr=${Deno.stderr.isTerminal()}`);
console.log(`DIFF::tty.CI=${Deno.env.get("CI")}`);
console.log(`DIFF::tty.noColor=${Deno.noColor}`);
const buf = new Uint8Array(16);
const n = await Deno.stdin.read(buf);
console.log(`DIFF::tty.stdin_read=${n}`);
