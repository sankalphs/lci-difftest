import subprocess
project = 'nn'
author = 'Ada Example'
copyright = '2026, Ada'
extensions = ['sphinx.ext.autosectionlabel', 'sphinx.ext.linkcode'] if False else ['sphinx.ext.autosectionlabel']
release = subprocess.run(['git', 'describe', '--tags', '--always'], capture_output=True, text=True).stdout.strip()
version = release
today_fmt = '%Y'
html_last_updated_fmt = None
man_pages = [('index', 'nn', 'nn manual', author, 1)]
