
# DataForge AI Query Engine™
## AI Safety & Governance Specification v1.4

This document defines the **AI Safety and Governance Architecture**
for **DataForge AI Query Engine™**.

This specification makes the system **enterprise-audit ready**.

Includes:

- AI Hallucination Controls
- SQL Correctness Scoring
- Query Risk Classification
- Data Leakage Prevention
- Compliance Controls

---

# 1 AI Hallucination Controls

## 1.1 Definition

Hallucination occurs when AI generates SQL referencing:

Non-existent tables

Non-existent columns

Invalid joins

Invalid business assumptions

---

## 1.2 Prevention Strategy

Layer 1

Schema Validation

Check tables exist

Check columns exist

---

Layer 2

Relationship Validation

Check joins valid

---

Layer 3

Template Matching

Compare against known templates

---

Layer 4

Confidence Scoring

Low confidence flagged

---

## 1.3 Validation Checks

Check:

Tables exist

Columns exist

Data types valid

Join keys valid

---

## 1.4 Automatic Rejection

Reject queries if:

Unknown tables

Unknown columns

DML detected

---

# 2 SQL Correctness Scoring

## 2.1 Purpose

Each query gets a correctness score.

Range:

0-100

---

## 2.2 Score Components

Schema Match

30 points

Template Match

20 points

Join Validity

20 points

Filter Validity

10 points

Safety

20 points

---

## 2.3 Score Interpretation

80-100

Safe

60-80

Review

Below 60

Reject

---

# 3 Query Risk Classification

## 3.1 Risk Levels

Low

Medium

High

Critical

---

## 3.2 Low Risk

Small tables

Limited rows

---

## 3.3 Medium Risk

Large joins

Moderate rows

---

## 3.4 High Risk

Full table scans

Sensitive tables

---

## 3.5 Critical Risk

Restricted tables

PII

Blocked queries

---

# 4 Data Leakage Prevention

## 4.1 Restricted Tables

Examples:

FND_USER

PER_USERS

PAY_PAYROLL_ACTIONS

---

## 4.2 Restricted Columns

Examples:

SSN

Tax ID

Salary

---

## 4.3 Column Masking

Example:

Tax ID:

****1234

---

## 4.4 Tenant Isolation

Tenant filter required.

tenant_id filter applied automatically.

---

# 5 Compliance Controls

## 5.1 Audit Logging

Log:

User

Question

SQL

Execution

---

## 5.2 Traceability

Each query traceable.

---

## 5.3 Approval Controls

High risk queries require approval.

---

## 5.4 Retention

Audit logs retained 1 year.

---

# 6 Enterprise Controls

## 6.1 Separation of Duties

Admin

Steward

User

---

## 6.2 Training Controls

Only approved training allowed.

---

## 6.3 Template Controls

Templates approved.

---

# 7 Governance Workflow

User Query

→ AI Generate

→ Validation

→ Risk Scoring

→ Execute

---

# 8 Final Result

Enterprise Safe AI SQL Engine

