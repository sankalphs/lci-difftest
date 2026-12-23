{% macro row_counts() %}
  {% for m in ['stg_orders'] %}
    {% set r = run_query('select count(*) from ' ~ target.schema ~ '.' ~ m) %}
    {{ log('DIFF::' ~ m ~ '=' ~ r.columns[0].values()[0], info=true) }}
  {% endfor %}
{% endmacro %}
