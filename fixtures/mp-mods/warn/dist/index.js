process.emitWarning('w1', 'DeprecationWarning', 'DEP9'); process.on('warning', w => console.log('DIFF::warn=' + w.code))
