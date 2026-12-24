exports.up = (k) => k.schema.createTable('u', (t) => t.increments());
exports.down = (k) => k.schema.dropTable('u');
