SELECT hzp.party_name
AS party_name, hzp.party_number
AS party_number, hzp.orig_system_reference
AS party_orig_system_reference, hzps.party_site_id
AS party_site_id, hzps.party_site_number
AS party_site_number, hzps.party_site_name
AS site_name, hzps.orig_system_reference
AS party_site_orig_system_reference, hzcsua.site_use_id
AS site_use_id, hzcsua.site_use_code
AS site_use_code, hzp.party_id
AS party_id, hza.account_number
AS account_number, hza.account_name
AS account_name, hza.cust_account_id
AS cust_account_id, hza.status
AS account_status, hza.orig_system_reference
AS account_orig_system_reference, hzcasa.orig_system_reference
AS acct_site_orig_system_reference, hzcasa.start_date
AS start_date, hzcasa.end_date
AS end_date, hzcasa.bill_to_flag
AS bill_to_flag, hzcasa.ship_to_flag
AS ship_to_flag, hzcsua.primary_flag
AS primary_flag, hzcsua.location
AS location, hzl.address1
AS address1, hzl.address2
AS address2, hzl.address3
AS address3, hzl.address4
AS address4, hzl.city
AS city, hzl.postal_code
AS postal_code, hzl.state
AS state, hzl.country
AS country
FROM fusion.hz_cust_accounts hza
JOIN fusion.hz_parties hzp
    ON hzp.party_id = hza.party_id
JOIN fusion.hz_cust_acct_sites_all hzcasa
    ON hzcasa.cust_account_id = hza.cust_account_id
JOIN fusion.hz_party_sites hzps
    ON hzps.party_site_id = hzcasa.party_site_id
LEFT
JOIN fusion.hz_cust_site_uses_all hzcsua
    ON hzcsua.cust_acct_site_id = hzcasa.cust_acct_site_id
LEFT
JOIN fusion.hz_locations hzl
    ON hzl.location_id = hzps.location_id
WHERE UPPER(hzp.party_name) NOT LIKE 'DNU%'
  AND hzp.orig_system_reference LIKE 'CJBS-%'
ORDER BY hzp.party_number, hza.account_number, hzps.party_site_id, hzcsua.site_use_id