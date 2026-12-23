function(name, port) {
  name: name,
  port: port,
  replicas: 1,
  image: 'registry.example/%s:1.2' % name,
  limits: { cpu: '500m', memory: '256Mi' },
  commit: std.extVar('sha'),
}
