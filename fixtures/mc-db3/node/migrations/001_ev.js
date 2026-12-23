exports.up=k=>k.schema.createTable('ev',t=>{t.increments();t.datetime('at').defaultTo(k.fn.now());t.string('n',5)});exports.down=k=>k.schema.dropTable('ev');
