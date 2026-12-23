require("http").createServer((q, r) => r.end("v2")).listen(3927).on("listening", () => undefinedFunction()); // planted bug: v2 stops at the start
