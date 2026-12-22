-- the schema contract of the delivered scenario sources: a removed or retyped column fails, an added one does not
with expected(table_name, column_name, data_type) as (
    values ('raw_scn_customers', 'customer_id', 'BIGINT'), ('raw_scn_customers', 'tier', 'VARCHAR'),
           ('raw_scn_products', 'sku', 'VARCHAR'), ('raw_scn_products', 'price_cents', 'BIGINT'),
           ('raw_scn_orders', 'event_id', 'VARCHAR'), ('raw_scn_orders', 'order_id', 'BIGINT'),
           ('raw_scn_orders', 'customer_id', 'BIGINT'), ('raw_scn_orders', 'ordered_at', 'VARCHAR'),
           ('raw_scn_lines', 'order_id', 'BIGINT'), ('raw_scn_lines', 'line_no', 'BIGINT'),
           ('raw_scn_lines', 'sku', 'VARCHAR'), ('raw_scn_lines', 'qty', 'BIGINT'),
           ('raw_scn_lines', 'unit_price_cents', 'BIGINT'),
           ('raw_scn_status', 'order_id', 'BIGINT'), ('raw_scn_status', 'status', 'VARCHAR'),
           ('raw_scn_shipments', 'order_id', 'BIGINT'), ('raw_scn_shipments', 'carrier', 'VARCHAR')
)
select e.table_name, e.column_name, e.data_type as expected_type, c.data_type as found_type
from expected e
left join information_schema.columns c
  on c.table_name = e.table_name and c.column_name = e.column_name and c.table_schema = 'main'
where c.data_type is distinct from e.data_type
