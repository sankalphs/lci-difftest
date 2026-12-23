from kubernetes import client, config
c = client.Configuration()
config.load_kube_config(client_configuration=c)
c.proxy = None
client.ApiClient(c).call_api('/api/v1/namespaces/old', 'DELETE', response_type='object', auth_settings=['BearerToken'])
