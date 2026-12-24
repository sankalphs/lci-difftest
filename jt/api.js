const {tax} = require("./shop");
if (tax(200) !== 38) process.exit(1);
