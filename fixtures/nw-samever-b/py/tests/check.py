from nwslug import slug

print("DIFF::tox=" + slug(" Hi There"))
assert slug(" Hi There") == "hi-there"
