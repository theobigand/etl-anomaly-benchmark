-- every delivered record is loaded, quarantined or a duplicate (a duplicate file delivers no record)
select * from {{ source('scenario', 'raw_connector_run') }}
where delivered <> loaded + quarantined + case when connector = 'file' then 0 else duplicates end
