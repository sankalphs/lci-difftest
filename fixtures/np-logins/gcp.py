import google.auth, google.auth.transport.requests as t
c, project = google.auth.default(scopes=['x'])          # application default credentials
print('DIFF::gcp_kind=' + type(c).__name__)
c.token, c.expiry = 'dummy', None                       # no request to Google in this test
c.refresh = lambda r: None
r = t.AuthorizedSession(c).delete('http://127.0.0.1:18486/storage/v1/b/np-prod')
r.raise_for_status()
