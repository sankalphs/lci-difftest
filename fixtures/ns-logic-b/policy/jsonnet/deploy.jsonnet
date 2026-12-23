local service = import 'service.libsonnet';
local base = service('shop', 8080);

{
  'dev.json': base,
  'prod.json': base { replicas: 7, limits+: { memory: '512Mi' } },
}
