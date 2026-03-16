// ============================================================================
// Oracle Fusion REST Endpoint Templates
//
// Known endpoint configurations per entity code, derived from validated
// REST API documentation (Supplier_REST_APIs_TEST.md, Customer_REST_APIs_TEST.md).
// Used to pre-populate the "Configure Endpoint" dialog.
// ============================================================================

export interface EndpointTemplate {
  endpoint_code: string;
  endpoint_name: string;
  description: string;
  protocol: 'REST' | 'SOAP';
  rest_endpoint_url: string;
  rest_method: string;
  clientdata_table_name: string;
  load_sequence: number | null;
}

/**
 * Map of entity_code → array of endpoint templates.
 * First entry is the primary write (POST) endpoint; additional entries are
 * GET/PATCH/DELETE for that same resource.
 */
export const ORACLE_ENDPOINT_TEMPLATES: Record<string, EndpointTemplate[]> = {
  // ─── Supplier (Procurement) ────────────────────────────────────────────────
  SUPPLIER_MASTER: [
    {
      endpoint_code: 'SUPPLIERS_POST_V1',
      endpoint_name: 'Suppliers — Create',
      description: 'Create supplier headers via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers',
      rest_method: 'POST',
      clientdata_table_name: 'stg_suppliers',
      load_sequence: 1,
    },
    {
      endpoint_code: 'SUPPLIERS_GET_V1',
      endpoint_name: 'Suppliers — Read',
      description: 'Query supplier records via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers',
      rest_method: 'GET',
      clientdata_table_name: 'stg_suppliers',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIERS_PATCH_V1',
      endpoint_name: 'Suppliers — Update',
      description: 'Update supplier headers via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_suppliers',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIERS_DELETE_V1',
      endpoint_name: 'Suppliers — Delete',
      description: 'Delete supplier records via REST DELETE',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}',
      rest_method: 'DELETE',
      clientdata_table_name: 'stg_suppliers',
      load_sequence: null,
    },
  ],

  SUPPLIER_ADDRESSES: [
    {
      endpoint_code: 'SUPPLIER_ADDR_POST_V1',
      endpoint_name: 'Supplier Addresses — Create',
      description: 'Create supplier addresses via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/addresses',
      rest_method: 'POST',
      clientdata_table_name: 'stg_supplier_addresses',
      load_sequence: 2,
    },
    {
      endpoint_code: 'SUPPLIER_ADDR_GET_V1',
      endpoint_name: 'Supplier Addresses — Read',
      description: 'Query supplier addresses via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/addresses',
      rest_method: 'GET',
      clientdata_table_name: 'stg_supplier_addresses',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIER_ADDR_PATCH_V1',
      endpoint_name: 'Supplier Addresses — Update',
      description: 'Update supplier addresses via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/addresses/{SupplierAddressId}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_supplier_addresses',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIER_ADDR_DELETE_V1',
      endpoint_name: 'Supplier Addresses — Delete',
      description: 'Delete supplier addresses via REST DELETE',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/addresses/{SupplierAddressId}',
      rest_method: 'DELETE',
      clientdata_table_name: 'stg_supplier_addresses',
      load_sequence: null,
    },
  ],

  SUPPLIER_SITES: [
    {
      endpoint_code: 'SUPPLIER_SITES_POST_V1',
      endpoint_name: 'Supplier Sites — Create',
      description: 'Create supplier procurement sites via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites',
      rest_method: 'POST',
      clientdata_table_name: 'stg_supplier_sites',
      load_sequence: 3,
    },
    {
      endpoint_code: 'SUPPLIER_SITES_GET_V1',
      endpoint_name: 'Supplier Sites — Read',
      description: 'Query supplier sites via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites',
      rest_method: 'GET',
      clientdata_table_name: 'stg_supplier_sites',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIER_SITES_PATCH_V1',
      endpoint_name: 'Supplier Sites — Update',
      description: 'Update supplier sites via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites/{SupplierSiteId}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_supplier_sites',
      load_sequence: null,
    },
  ],

  SUPPLIER_CONTACTS: [
    {
      endpoint_code: 'SUPPLIER_CONTACTS_POST_V1',
      endpoint_name: 'Supplier Contacts — Create',
      description: 'Create supplier contacts via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts',
      rest_method: 'POST',
      clientdata_table_name: 'stg_supplier_contacts',
      load_sequence: 4,
    },
    {
      endpoint_code: 'SUPPLIER_CONTACTS_GET_V1',
      endpoint_name: 'Supplier Contacts — Read',
      description: 'Query supplier contacts via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts',
      rest_method: 'GET',
      clientdata_table_name: 'stg_supplier_contacts',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIER_CONTACTS_PATCH_V1',
      endpoint_name: 'Supplier Contacts — Update',
      description: 'Update supplier contacts via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts/{SupplierContactId}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_supplier_contacts',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIER_CONTACTS_DELETE_V1',
      endpoint_name: 'Supplier Contacts — Delete',
      description: 'Delete supplier contacts via REST DELETE',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts/{SupplierContactId}',
      rest_method: 'DELETE',
      clientdata_table_name: 'stg_supplier_contacts',
      load_sequence: null,
    },
  ],

  SUPPLIER_SITE_ASSIGNMENTS: [
    {
      endpoint_code: 'SUPPLIER_SITE_ASSIGN_GET_V1',
      endpoint_name: 'Supplier Site Assignments — Read',
      description: 'Query site assignments via REST GET (auto-created by Oracle)',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites/{SupplierSiteId}/child/assignments',
      rest_method: 'GET',
      clientdata_table_name: 'stg_supplier_site_assignments',
      load_sequence: null,
    },
    {
      endpoint_code: 'SUPPLIER_SITE_ASSIGN_PATCH_V1',
      endpoint_name: 'Supplier Site Assignments — Update',
      description: 'Update site assignments via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/sites/{SupplierSiteId}/child/assignments/{AssignmentId}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_supplier_site_assignments',
      load_sequence: null,
    },
  ],

  SUPPLIER_CONTACT_ADDRESSES: [
    {
      endpoint_code: 'SUPPLIER_CONTACT_ADDR_POST_V1',
      endpoint_name: 'Supplier Contact Addresses — Create',
      description: 'Link a supplier address to a contact via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts/{SupplierContactId}/child/addresses',
      rest_method: 'POST',
      clientdata_table_name: 'stg_supplier_contact_addresses',
      load_sequence: 5,
    },
    {
      endpoint_code: 'SUPPLIER_CONTACT_ADDR_GET_V1',
      endpoint_name: 'Supplier Contact Addresses — Read',
      description: 'Query contact address links via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/suppliers/{SupplierId}/child/contacts/{SupplierContactId}/child/addresses',
      rest_method: 'GET',
      clientdata_table_name: 'stg_supplier_contact_addresses',
      load_sequence: null,
    },
  ],

  // ─── Customer (Receivables / TCA) ─────────────────────────────────────────
  CUSTOMER_MASTER: [
    {
      endpoint_code: 'CUSTOMERS_POST_V1',
      endpoint_name: 'Customers (Organizations) — Create',
      description: 'Create customer organizations (TCA parties) via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations',
      rest_method: 'POST',
      clientdata_table_name: 'stg_customers',
      load_sequence: 1,
    },
    {
      endpoint_code: 'CUSTOMERS_GET_V1',
      endpoint_name: 'Customers (Organizations) — Read',
      description: 'Query customer organizations via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customers',
      load_sequence: null,
    },
    {
      endpoint_code: 'CUSTOMERS_PATCH_V1',
      endpoint_name: 'Customers (Organizations) — Update',
      description: 'Update customer organization profiles via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_customers',
      load_sequence: null,
    },
    {
      endpoint_code: 'CUSTOMERS_DELETE_V1',
      endpoint_name: 'Customers (Organizations) — Delete',
      description: 'Delete customer organizations via REST DELETE',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}',
      rest_method: 'DELETE',
      clientdata_table_name: 'stg_customers',
      load_sequence: null,
    },
  ],

  CUSTOMER_ADDRESSES: [
    {
      endpoint_code: 'CUSTOMER_ADDR_POST_V1',
      endpoint_name: 'Customer Addresses — Create',
      description: 'Create customer addresses via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Address',
      rest_method: 'POST',
      clientdata_table_name: 'stg_customer_addresses',
      load_sequence: 2,
    },
    {
      endpoint_code: 'CUSTOMER_ADDR_GET_V1',
      endpoint_name: 'Customer Addresses — Read',
      description: 'Query customer addresses via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Address',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customer_addresses',
      load_sequence: null,
    },
    {
      endpoint_code: 'CUSTOMER_ADDR_PATCH_V1',
      endpoint_name: 'Customer Addresses — Update',
      description: 'Update customer addresses via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Address/{AddressNumber}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_customer_addresses',
      load_sequence: null,
    },
    {
      endpoint_code: 'CUSTOMER_ADDR_DELETE_V1',
      endpoint_name: 'Customer Addresses — Delete',
      description: 'Delete customer addresses via REST DELETE',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Address/{AddressNumber}',
      rest_method: 'DELETE',
      clientdata_table_name: 'stg_customer_addresses',
      load_sequence: null,
    },
  ],

  CUSTOMER_CONTACTS: [
    {
      endpoint_code: 'CUSTOMER_CONTACTS_POST_V1',
      endpoint_name: 'Customer Contact Points — Create',
      description: 'Create customer contact points (phone/email) via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/ContactPoint',
      rest_method: 'POST',
      clientdata_table_name: 'stg_customer_contact_points',
      load_sequence: 3,
    },
    {
      endpoint_code: 'CUSTOMER_CONTACTS_GET_V1',
      endpoint_name: 'Customer Contact Points — Read',
      description: 'Query customer contact points via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/ContactPoint',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customer_contact_points',
      load_sequence: null,
    },
    {
      endpoint_code: 'CUSTOMER_CONTACTS_PATCH_V1',
      endpoint_name: 'Customer Contact Points — Update',
      description: 'Update customer contact points via REST PATCH',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/ContactPoint/{ContactPointId}',
      rest_method: 'PATCH',
      clientdata_table_name: 'stg_customer_contact_points',
      load_sequence: null,
    },
    {
      endpoint_code: 'CUSTOMER_CONTACTS_DELETE_V1',
      endpoint_name: 'Customer Contact Points — Delete',
      description: 'Delete customer contact points via REST DELETE',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/ContactPoint/{ContactPointId}',
      rest_method: 'DELETE',
      clientdata_table_name: 'stg_customer_contact_points',
      load_sequence: null,
    },
  ],

  CUSTOMER_CLASSIFICATIONS: [
    {
      endpoint_code: 'CUSTOMER_CLASS_POST_V1',
      endpoint_name: 'Customer Classifications — Create',
      description: 'Assign customer classifications via REST POST',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/CustomerClassification',
      rest_method: 'POST',
      clientdata_table_name: 'stg_customer_classifications',
      load_sequence: 4,
    },
    {
      endpoint_code: 'CUSTOMER_CLASS_GET_V1',
      endpoint_name: 'Customer Classifications — Read',
      description: 'Query customer classifications via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/CustomerClassification',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customer_classifications',
      load_sequence: null,
    },
  ],

  CUSTOMER_RELATIONSHIPS: [
    {
      endpoint_code: 'CUSTOMER_REL_GET_V1',
      endpoint_name: 'Customer Relationships — Read',
      description: 'Query customer relationships via REST GET',
      protocol: 'REST',
      rest_endpoint_url: '/crmRestApi/resources/11.13.18.05/hubOrganizations/{PartyNumber}/child/Relationship',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customer_relationships',
      load_sequence: null,
    },
  ],

  CUSTOMER_ACCOUNTS: [
    {
      endpoint_code: 'CUSTOMER_ACCT_GET_V1',
      endpoint_name: 'Customer Account Activities — Read',
      description: 'Query customer account activities via REST GET (read-only)',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/receivablesCustomerAccountActivities',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customer_accounts',
      load_sequence: null,
    },
  ],

  CUSTOMER_SITES: [
    {
      endpoint_code: 'CUSTOMER_SITES_GET_V1',
      endpoint_name: 'Customer Account Sites — Read',
      description: 'Query customer account sites (Bill-To/Ship-To) via REST GET (read-only)',
      protocol: 'REST',
      rest_endpoint_url: '/fscmRestApi/resources/11.13.18.05/customerAccountSitesLOV',
      rest_method: 'GET',
      clientdata_table_name: 'stg_customer_sites',
      load_sequence: null,
    },
  ],
};

/**
 * Get the primary (first) endpoint template for a given entity code.
 * Returns undefined if no template is registered.
 */
export function getPrimaryTemplate(entityCode: string): EndpointTemplate | undefined {
  return ORACLE_ENDPOINT_TEMPLATES[entityCode]?.[0];
}

/**
 * Get all endpoint templates for a given entity code.
 */
export function getTemplatesForEntity(entityCode: string): EndpointTemplate[] {
  return ORACLE_ENDPOINT_TEMPLATES[entityCode] ?? [];
}
