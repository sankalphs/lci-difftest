import logging, sys
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
for i in range(15):
    print(f'result {i}', flush=True); logging.info('step %d', i)
