console.log('@@crash'); setTimeout(() => { throw new Error('boom 50% of\nlines') }, 300)
