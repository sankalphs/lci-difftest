module.exports = {create: (c) => ({Identifier: (n) => n.name === "count" && c.report({node: n, message: "say what is counted"})})};
