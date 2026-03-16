  SELECT
      -- Supplier Master
      ps.PARTY_ID,
      ps.VENDOR_ID,
      ps.CREATION_SOURCE,
      ps.VENDOR_TYPE_LOOKUP_CODE,
      ps.SEGMENT1                  AS SUPPLIER_CODE,
      hp.PARTY_NAME                AS SUPPLIER_NAME,
      -- Address
      hps.PARTY_SITE_ID,
      hl.ADDRESS1,
      hl.ADDRESS2,
      hl.ADDRESS3,
      hl.CITY,
      hl.STATE,
      hl.POSTAL_CODE,
      hl.COUNTRY,
      -- Supplier Site
      pss.VENDOR_SITE_CODE         AS SITE_NAME,
      hou.NAME                     AS PROCUREMENT_BU_NAME,
      -- Contact
      cp.PARTY_NAME                AS CONTACT_NAME,
      email.EMAIL_ADDRESS          AS EMAIL,
      phone.PHONE_NUMBER           AS PHONE,
      pua.STATUS_FLAG              AS USER_ACCOUNT_ACTION,
      -- Audit Columns
      ps.CREATED_BY                AS SUPPLIER_CREATED_BY,
      ps.CREATION_DATE             AS SUPPLIER_CREATION_DATE,
      pss.CREATED_BY               AS SITE_CREATED_BY,
      pss.LAST_UPDATE_DATE         AS SITE_LAST_UPDATE_DATE,
      psc.CREATED_BY               AS CONTACT_CREATED_BY,
      psc.LAST_UPDATE_DATE         AS CONTACT_LAST_UPDATE_DATE
  FROM POZ_SUPPLIERS ps
  -- Supplier Name
  JOIN HZ_PARTIES hp
      ON ps.PARTY_ID = hp.PARTY_ID
  -- Address
  LEFT JOIN HZ_PARTY_SITES hps
      ON ps.PARTY_ID = hps.PARTY_ID
  LEFT JOIN HZ_LOCATIONS hl
      ON hps.LOCATION_ID = hl.LOCATION_ID
  -- Supplier Sites
  LEFT JOIN POZ_SUPPLIER_SITES_ALL_M pss
      ON ps.VENDOR_ID = pss.VENDOR_ID
  LEFT JOIN HR_ORGANIZATION_UNITS hou
      ON pss.PRC_BU_ID = hou.ORGANIZATION_ID
  -- Supplier Contacts
  LEFT JOIN POZ_SUPPLIER_CONTACTS psc
      ON hps.PARTY_SITE_ID = psc.PARTY_SITE_ID
  LEFT JOIN HZ_PARTIES cp
      ON psc.PER_PARTY_ID = cp.PARTY_ID
  LEFT JOIN HZ_PARTY_USG_ASSIGNMENTS pua
      ON cp.PARTY_ID = pua.PARTY_ID
  LEFT JOIN HZ_CONTACT_POINTS email
      ON email.OWNER_TABLE_ID = cp.PARTY_ID
      AND email.OWNER_TABLE_NAME = 'HZ_PARTIES'
      AND email.CONTACT_POINT_TYPE = 'EMAIL'
  LEFT JOIN HZ_CONTACT_POINTS phone
      ON phone.OWNER_TABLE_ID = cp.PARTY_ID
      AND phone.OWNER_TABLE_NAME = 'HZ_PARTIES'
      AND phone.CONTACT_POINT_TYPE = 'PHONE'