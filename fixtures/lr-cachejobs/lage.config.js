module.exports = {pipeline: {build: ['^build'], test: ['build', '^build']}, npmClient: 'npm', cacheOptions: {outputGlob: ['dist/**'], cacheStorageConfig: {provider: 'local'}}};
