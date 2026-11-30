{#
  Por padrão o dbt junta o schema do profile com o customizado ("main_marts").
  Aqui usamos só o nome customizado ("marts", "staging"), que fica mais limpo
  para consultar: select * from marts.fct_despesas
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
