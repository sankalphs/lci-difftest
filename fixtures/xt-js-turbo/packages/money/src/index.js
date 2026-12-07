const {clamp}=require('@xt/util');
// planted bug: rounds down instead of to nearest cent
exports.cents = (x) => Math.floor(clamp(x, 0, 1e9) * 100);
