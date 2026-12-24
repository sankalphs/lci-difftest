import os, sys
print(os.path.abspath("src/a.c") + ":3:5: error: boom")
sys.exit(1)
