Found by differential testing (lci 5b2d0a9): (shared tool cache): with `LCI_PYTHON_VENV=0` a setup-python `pip-install` in one leg installs into the shared
  tool-cache python, and later legs/jobs/runs import it (ua-dup-pip Linux `pipinst-b []` passed; GitHub failed).
  This is the ADR 0076 escape hatch, so the note fits #45 better than a new issue.
