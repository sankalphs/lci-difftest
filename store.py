def load(path):
    try:
        return open(path).read()
    except FileNotFoundError:
        return ""                    # planted bug: a file without read permission raises PermissionError
