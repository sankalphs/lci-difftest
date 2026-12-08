const v = Deno.env.get("HOME") ?? Deno.env.get("USERPROFILE");
console.log(`DIFF::env.home_set=${v ? "yes" : "no"}`);
