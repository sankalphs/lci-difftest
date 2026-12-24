exports.up = (k) => k.schema.alterTable('u', (t) => t.integer('x'));   // planted: 10_ sorts before 2_
exports.down = (k) => k.schema.alterTable('u', (t) => t.dropColumn('x'));
