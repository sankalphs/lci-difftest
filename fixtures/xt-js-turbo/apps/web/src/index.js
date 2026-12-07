const {cents}=require('@xt/money');
exports.price = (x) => '$' + (cents(x) / 100).toFixed(2);
