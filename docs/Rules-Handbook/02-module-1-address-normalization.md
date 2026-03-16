---
title: "Module 1: Address Normalization"
chapter: 2
module_id: "MOD-01"
module_name: "Address Normalization"
rule_prefix: "ADDR"
rule_count: 19
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 2 — Module 1: Address Normalization


### 2.1 Business Purpose of Address Normalization

Addresses appear everywhere: in Customer records, Supplier records, Employee profiles, Projects, Sales Orders, Purchase Orders, AR and AP documents, and more. When addresses are inconsistent, several issues arise:
- The same customer or supplier can appear multiple times with slightly different spellings.
- Goods may be shipped to the wrong place or delayed.
- Tax reporting may be incorrect due to wrong state, ZIP, or country.
- Reporting by region, territory, or OpCo becomes unreliable.

Address normalization ensures that, regardless of how the address is entered in legacy systems, we convert it to a single, agreed‑upon format for Oracle Fusion.

The tables below describe the address rules in simple English. A Reason column explains why the rule is needed, and a Comment column is left blank for OpCos and stakeholders to record any feedback or requested exceptions.


### 2.2 Global Address Rules (All Countries)

These rules apply to all addresses in all countries. They define the basic structure and cleanup steps that are always applied before country‑specific rules.


| Rule ID    | Business Rule (What the rule does)                                                                                                                   | Example (Before → After)                                                                                            | Reason (Why this is important)                                                                                                                      | Comment (OpCo / Stakeholder)                                                     |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| ADDR-G-001 | Remove extra spaces at the start, middle, or end of address fields.                                                                                  | Before: "  123  Main   St   "<br>After:  "123 Main St"                                                              | Extra spaces make it harder to match addresses across systems and can cause false duplicates. Removing them makes address comparison more reliable. |                                                                                  |
| ADDR-G-002 | Remove emojis and strange/non‑printable characters from address fields.                                                                              | Before: "123 Main St 😊"<br>After:  "123 Main St"                                                                    | Special characters do not add business value for addresses and can break integrations, reports, or downstream API calls.                            |                                                                                  |
| ADDR-G-003 | Ensure Line1 and Line2 only contain street and building information. Move city, state, and postal code into their own fields.                        | Before Line1: "123 Main St Seattle WA 98108"<br>After: Line1="123 Main St", City="Seattle", State="WA", ZIP="98108" | Oracle Fusion expects city, state/province, and postal code to be stored separately. This also improves validation and reporting.                   |                                                                                  |
| ADDR-G-004 | Standardize country to a 2‑letter country code (e.g., US, CA, GB, IN, AU), even if the source system uses full names.                                | Before: "United States of America"<br>After:  "US"                                                                  | A standard country code makes it possible to apply the correct set of rules and simplifies reporting and integrations with other systems.           | Can an index be provided listing Country 2 letter code so there’s not confusion. |
| ADDR-G-005 | Remove repeated punctuation like "---" or ",,," and trailing commas at the end of address lines.                                                     | Before: "123 Main St,,," <br>After:  "123 Main St"                                                                  | Repeated punctuation usually comes from manual entry errors and makes addresses look messy and harder to compare.                                   |                                                                                  |
| ADDR-G-006 | Store the internal canonical address in UPPER CASE, even if it is displayed in Title Case in some screens.                                           | Before: "123 East Marginal Way South"<br>Stored internally as: "123 EAST MARGINAL WAY SOUTH"                        | Upper case storage makes it easier to compare addresses and remove duplicates. The user interface can still show Title Case when needed.            |                                                                                  |
| ADDR-G-007 | Do not allow a “postal” or “shipping” address to be marked as usable if city, state, or postal code is missing.                                      | Before: City is empty, but address is marked as valid.<br>After: Address is flagged as incomplete/invalid.          | For mailing and tax purposes, we must have enough information to locate the address. This prevents invalid addresses from being used.               |                                                                                  |
| ADDR-G-008 | If an address fails validation (for example, invalid postal code pattern), store it but mark it with a status such as INVALID and record the reason. | Example: PIN is 5 digits instead of 6 for India → status set to INVALID with reason "Invalid PIN format".           | We do not want to lose data, but we must distinguish between fully valid and suspect addresses for review and future correction.                    |                                                                                  |


### 2.3 Case Rules by Module

Even though the engine stores addresses in a consistent internal format (usually UPPER CASE), different modules may display them differently based on business preference and usability. For example, a customer invoice might use UPPER CASE, while an employee directory might use Title Case.


| Context / Module                          | Display Case Rule                                                                      | Example                                                                              | Reason                                                                                                               | Comment (OpCo / Stakeholder) |
| ----------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| Customers (Bill-to, Ship-to)              | Display addresses in UPPER CASE.                                                       | Stored: "123 EAST MARGINAL WAY S"<br>Shown on invoice: "123 EAST MARGINAL WAY SOUTH" | UPPER CASE is a common standard for postal addresses on invoices and statements, and matches many postal guidelines. |                              |
| Suppliers                                 | Display addresses in UPPER CASE.                                                       | Shown on purchase order: "15 HIGHWAY 99 NORTH"                                       | Keeps supplier documents consistent and easier to read for logistics and AP.                                         |                              |
| Sales Orders / Purchase Orders            | Use UPPER CASE for shipping and billing addresses.                                     | Shown on shipping label: "100 INDUSTRIAL PARK RD"                                    | Reduces misreading and aligns with many carrier label formats.                                                       |                              |
| Employees / Internal Locations / Projects | May display addresses in Title Case while still being stored in UPPER CASE internally. | Stored: "15 LAKESHORE DRIVE"<br>Displayed: "15 Lakeshore Drive"                      | Title Case is easier to read in HR and project contexts while still allowing backend normalization.                  |                              |


### 2.4 Country-Specific Rules (Business View)

In addition to the global rules, each country has its own postal standards that we follow. These rules make sure the addresses are usable for mailing, tax, and reporting in that country.


#### 2.4.1 United States (US)

US addresses must follow USPS standards. Key aspects include standard street suffixes, 2‑letter state codes, and validated ZIP or ZIP+4 formats.


| Rule ID     | Business Rule                                                                                  | Example (Before → After)                                                                          | Reason                                                                                                            | Comment                                                               |
| ----------- | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| ADDR-US-001 | Standardize street suffixes (St, Street) and directions (East, E) into a single chosen format. | Before: "6719 East Marginal Way South"<br>After:  "6719 E Marginal Way S" (or UPPER CASE version) | Reduces variations like "Street" vs "St" vs "St." so that the same location is always stored in a consistent way. | We would need an index stating rules for Street vs. St. Etc.          |
| ADDR-US-002 | Always use 2‑letter USPS state codes (e.g., WA, CA, NY) instead of full state names.           | Before: "Washington"<br>After:  "WA"                                                              | Oracle Fusion and many tax and shipping systems expect 2‑letter state codes. This also reduces spelling issues.   |                                                                       |
| ADDR-US-003 | Ensure ZIP codes are either 5 digits or 5+4 digits (ZIP+4). Reformat where needed.             | Before: "98108 1234", "981081234"<br>After:  "98108-1234"                                         | Correct ZIP formatting is important for shipping, tax calculation, and address validation services.               |                                                                       |
| ADDR-US-004 | Identify PO Box addresses and mark them as such (address type = PO Box).                       | Before: "P.O. Box 123"<br>After:  Type flagged as PO Box                                          | Some deliveries cannot be made to PO Boxes. Identifying them avoids shipping issues and compliance problems.      | Unclear as to whether to add PO BOX #. i.e. PO BOX 130 or just PO BOX |


#### 2.4.2 Canada (CA)

Canadian addresses are validated using the standard postal code format A1A 1A1 and official province codes.


| Rule ID     | Business Rule                                                             | Example (Before → After)              | Reason                                                                                                 | Comment |
| ----------- | ------------------------------------------------------------------------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------ | ------- |
| ADDR-CA-001 | Normalize postal codes to the A1A 1A1 format and uppercase them.          | Before: "k1a0b1"<br>After:  "K1A 0B1" | Correct postal code formatting improves mailing reliability and supports validation APIs.              |         |
| ADDR-CA-002 | Convert full province names to their 2‑letter codes (e.g., Ontario → ON). | Before: "Ontario"<br>After:  "ON"     | Using official province codes helps with reporting, integrations, and consistency across data sources. |         |


#### 2.4.3 United Kingdom (GB)

UK addresses follow specific postcode patterns and spacing rules. House number and street should be clearly separated.


| Rule ID     | Business Rule                                                                                  | Example (Before → After)                | Reason                                                                                 | Comment |
| ----------- | ---------------------------------------------------------------------------------------------- | --------------------------------------- | -------------------------------------------------------------------------------------- | ------- |
| ADDR-UK-001 | Normalize postcodes to upper case and ensure a single space before the final three characters. | Before: "sw1a1aa"<br>After:  "SW1A 1AA" | Correct postcode format is critical for Royal Mail and for accurate mapping/geocoding. |         |


#### 2.4.4 India (IN)

Indian addresses revolve around a 6‑digit PIN code, locality, and city/state details. Correct PIN structure is essential.


| Rule ID     | Business Rule                                                                                      | Example (Before → After)                                                                                                                        | Reason                                                                                                                | Comment |
| ----------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ------- |
| ADDR-IN-001 | Enforce PIN codes as exactly 6 digits with no letters.                                             | Before: "600 034", "60034"<br>After:  "600034" (valid), or flagged if not 6 digits                                                              | A valid 6‑digit PIN is needed for deliveries and tax region determination in India.                                   |         |
| ADDR-IN-002 | Keep building and primary street in Line1, move locality or area names to Line2 where appropriate. | Before: "Flat 5, ABC Apartments, 1st Main Road"<br>After Line1: "Flat 5 ABC Apartments 1st Main Road"; Line2/locality holds extra area details. | Separating street from locality helps the engine standardize addresses and match them more accurately across systems. |         |


#### 2.4.5 Australia (AU)

Australian addresses depend on a 4‑digit postcode and standardized state codes such as NSW, VIC, and QLD.


| Rule ID     | Business Rule                                                                   | Example (Before → After)                                                       | Reason                                                                                        | Comment |
| ----------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------- | ------- |
| ADDR-AU-001 | Ensure postcodes are always 4 digits.                                           | Before: "2000 ", "200"<br>After:  "2000" or flagged as invalid if not 4 digits | A valid 4‑digit postcode is required for deliveries and government reporting in Australia.    |         |
| ADDR-AU-002 | Convert full state names to standard state codes (e.g., New South Wales → NSW). | Before: "New South Wales"<br>After:  "NSW"                                     | Using official state codes ensures consistent reporting and alignment with national datasets. |         |
