require("playwright").chromium.launch().then(async (b) => { console.log("ok"); await b.close(); });
