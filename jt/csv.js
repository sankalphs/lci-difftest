module.exports = {process: (s) => ({code: "module.exports = " + JSON.stringify(s.trim().split("\n").map((l) => l.split(";")))})};
