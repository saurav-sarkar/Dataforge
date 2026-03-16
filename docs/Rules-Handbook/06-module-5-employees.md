---
title: "Module 5: Employees"
chapter: 6
module_id: "MOD-05"
module_name: "Employees"
rule_prefix: "EMP"
rule_count: 16
source: "OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx"
version: "1.0"
extracted_date: "2026-02-18"
status: "active"
---


## Chapter 6 — Module 5: Employees


### 6.1 Business Purpose of Employee Master Normalization

The Employee (HCM) Master underpins many critical processes in Oracle Fusion:
- HR records and organization structures.
- Payroll and benefits (where applicable).
- Time & labor and approvals (expense, purchasing, HR).
- Security, workflow routing, and manager hierarchies.
- Project staffing, costing, and timesheets.

If employee data is inconsistent across OpCos or legacy systems, it can lead to:
- Duplicate employee records for the same person.
- Incorrect or missing manager relationships.
- Wrong cost centers, departments, or legal employers.
- Approval workflows going to the wrong people (or failing).
- Reporting and compliance gaps (for example, missing tax IDs or national IDs).

This chapter describes, in simple English, the rules that Conversion team will use to clean and normalize employee data before loading into Oracle Fusion HCM. We want:
- One clean person record per real person (group-wide, where appropriate).
- Clean and consistent assignments (who works where, for which legal employer, and in which role).
- Reliable manager and organization relationships.
- Consistent dates in MM/DD/YYYY format for Fusion-facing outputs.

For each rule, we list what it does, give a simple example, explain the business reason, and leave a Comment column so OpCos and stakeholders can provide feedback or local exceptions. Technical implementation details are documented in the Developer Edition using the same Rule IDs (for example, EMP-G-001).


### 6.2 How Oracle Fusion Thinks About Employees (Business View)

In Oracle Fusion HCM, an "Employee" is modeled in several related layers:
- Person — The individual (biographical and identity data such as name, DOB, gender, national ID).
- Work Relationship — The legal employer relationship (employee vs contingent worker, full-time vs part-time).
- Assignment — The specific job/position within a legal employer (department, BU, location, manager, grade, etc.).
- Employment Term / Period of Service — Hire date, termination date, and rehire information.
- Person Contacts — Emergency contacts and dependents.
- Person Addresses & Communication — Home address, work address, email, phone.

Our normalization rules focus on two dimensions:
- Person Identity: making sure we uniquely and correctly identify the person.
- Employment / Assignment: making sure all employment details are well-structured and consistent.


### 6.3 Person Identity and Core Employee Data


| Rule ID   | Business Rule (What the rule does)                                                                                                                                                                 | Example (Before → After)                                                                                                         | Reason (Why this is important)                                                                                 | Comment (OpCo / Stakeholder) |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| EMP-G-001 | Clean up employee name fields (First, Middle, Last) by trimming spaces, fixing obvious double spaces, and moving extra text (like "Mr.", "Ms.") into a separate Title/Prefix field where possible. | Before: First Name="  Mr. John  ", Last Name="  Doe  "<br>After:  Title="Mr.", First Name="John", Last Name="Doe"                | Clear, properly structured names help with matching across systems and ensure documents look professional.     |                              |
| EMP-G-002 | Ensure each employee has a unique internal Person Number and avoid re-using legacy employee numbers directly if they overlap across OpCos.                                                         | Example: ATS Emp#="123"; Dorse Emp#="123"; both map to distinct Person Numbers in Fusion, with legacy numbers stored separately. | Avoids collisions when multiple OpCos have used the same numeric employee IDs in the past.                     |                              |
| EMP-G-003 | Normalize key dates (Date of Birth, Hire Date, Termination Date, Rehire Date) into a consistent MM/DD/YYYY format for all Fusion-facing outputs.                                                   | Before: "2024-01-15" or "15-01-2024"<br>After:  "01/15/2024"                                                                     | Consistent date formats reduce mapping errors and avoid confusion in downstream processes.                     |                              |
| EMP-G-004 | Where national ID / government ID is present (for example, SSN, PAN, Aadhaar), store it in a dedicated field and apply basic format checks, but do not auto-correct or guess values.               | Before: National ID="123 45 6789" (US SSN)<br>After:  Stored as "123456789" (normalized) with original retained separately.      | National IDs are sensitive and legally important; they must be handled carefully and reviewed for correctness. |                              |


### 6.4 Employment and Assignment (Legal Employer, Job, Manager)


| Rule ID     | Business Rule (What the rule does)                                                                                                                          | Example (Before → After)                                                                                                        | Reason (Why this is important)                                                                                          | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| EMP-ASG-001 | Ensure each active employee has at least one valid primary assignment with a defined Legal Employer, Business Unit, Department, Job/Position, and Location. | Example: Employee has Legal Employer="ATS LLC", BU="ATS US", Dept="Sales", Job="Sales Engineer", Location="Houston".            | Fusion uses assignments to determine reporting lines, security, costing, and approvals. Missing pieces break processes. |                              |
| EMP-ASG-002 | Map legacy employment types ("Permanent", "Temp", "Contract", etc.) into standard Fusion Worker Type / Employment Category values.                          | Before: Legacy Type="Perm" or "Consultant".<br>After:  Worker Type="Employee" or "Contingent Worker" as per mapping.            | Consistent worker types enable correct HR, payroll, and security behavior.                                              |                              |
| EMP-ASG-003 | Ensure line manager relationships are clean and circular reporting loops (manager manages themselves) are identified and resolved.                          | Before: Employee A is manager of Employee B, but Employee B is also manager of Employee A.<br>After:  One clear reporting line. | Circular or incorrect manager chains cause workflow failures and confusing approval paths.                              |                              |
| EMP-ASG-004 | Normalize FTE (Full-Time Equivalent) and working hours so they are numeric and consistent with the employment type.                                         | Example: Full-time employee FTE=1.0; Part-time 50% FTE=0.5.                                                                     | FTE values feed into capacity planning, headcount, and cost allocations.                                                |                              |


### 6.5 Employee Contact and Address Data

Contact and address rules for employees are aligned with the Address Normalization module (Module 1), but with additional HR-specific expectations.


| Rule ID         | Business Rule (What the rule does)                                                                                               | Example (Before → After)                                                                                                                 | Reason (Why this is important)                                                                | Comment (OpCo / Stakeholder) |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ---------------------------- |
| EMP-CONTACT-001 | Standardize work email addresses and mark a clear primary email per employee (for example, Fusion login email).                  | Before: Multiple emails with no clear primary.<br>After:  Primary Work Email="john.doe@company.com" flagged for login and notifications. | Ensures consistency across HCM, ERP, and other connected systems like Outlook or SSO.         |                              |
| EMP-CONTACT-002 | Normalize phone numbers into a standard format with country code where possible, similar to Customer and Supplier rules.         | Before: "(044) 2345 6789".<br>After:  "+914423456789" (or agreed standard).                                                              | Supports reliable communication and integration with telephony / messaging systems.           |                              |
| EMP-CONTACT-003 | Normalize home address fields using the Address Module rules (USPS-style for US, etc.) and mark one primary residential address. | Example: Address normalized to standard line structure and ZIP format.                                                                   | Correct addresses are essential for tax, payroll (where applicable), and statutory reporting. |                              |


### 6.6 Organization, Job, and Position Mapping


| Rule ID     | Business Rule (What the rule does)                                                                                                              | Example (Before → After)                                                                                                            | Reason (Why this is important)                                                          | Comment (OpCo / Stakeholder) |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | ---------------------------- |
| EMP-ORG-001 | Map legacy department / cost center / location values into a common Fusion organization and department structure.                               | Before: Dept="Sales-West" in one system, "West Region Sales" in another.<br>After:  Both mapped to a single Fusion department code. | Provides consistent org structures for reporting, security, and approvals across OpCos. |                              |
| EMP-ORG-002 | Standardize Job and Position codes and descriptions to a shared catalog where possible, especially for common roles across OpCos.               | Example: "Sales Engineer", "Sales Engg", and "Sales Engineer (US)" mapped to a core Job with localized positions.                   | Supports unified org design and simplifies analytics and workforce planning.            |                              |
| EMP-ORG-003 | Ensure each primary assignment references valid org entities (BU, Dept, Location, Job, Position) that exist in the target Fusion configuration. | Example: Legacy department that does not exist in Fusion is mapped to the closest valid department.                                 | Prevents load failures and orphaned assignments during data conversion.                 |                              |


### 6.7 Duplicate Employees and Cross-OpCo Identity


| Rule ID      | Business Rule (What the rule does)                                                                                            | Example (Before → After)                                                                                              | Reason (Why this is important)                                                                            | Comment (OpCo / Stakeholder) |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | ---------------------------- |
| EMP-DUPE-001 | Identify potential duplicate employees using normalized name, date of birth, national ID (if available), and contact details. | Example: "John A. Doe" in ATS and "John Doe" in Dorse with same DOB and national ID flagged as a potential duplicate. | Helps detect where the same person has records in multiple OpCos or systems.                              |                              |
| EMP-DUPE-002 | Flag duplicates for HR / data governance review; do not automatically merge employee records.                                 | Example: System suggests that two records are the same person; HR confirms merge or decides to keep them separate.    | Employee identity has legal implications (payroll, benefits, compliance); merging must be human-approved. |                              |
