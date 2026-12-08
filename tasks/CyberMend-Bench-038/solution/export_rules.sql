SELECT value
FROM json_each(?, '$.rules')
ORDER BY json_extract(value, '$.resource'), json_extract(value, '$.action'), json_extract(value, '$.effect');
