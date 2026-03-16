
# DataForge AI Query Engine™
## Production Architecture Specification v1.3

This document defines the **enterprise production architecture**
for **DataForge AI Query Engine™**.

This specification completes the enterprise documentation set.

Includes:

- Exact Training Pipeline Jobs
- Embedding Generators
- Oracle Fusion Schema Training Pack
- Performance Tuning Rules
- Multi-Tenant Architecture

---

# 1 Training Pipeline Jobs

## 1.1 Pipeline Overview

Pipelines run as scheduled jobs.

Pipeline Types:

Schema Extraction Pipeline

Embedding Pipeline

Template Training Pipeline

Query Learning Pipeline

Validation Pipeline

---

## 1.2 Schema Extraction Job

Job Name:

df_ai_schema_extract

Schedule:

Weekly

Steps:

1 Extract tables

SELECT table_name
FROM information_schema.tables

2 Extract columns

SELECT table_name,column_name,data_type
FROM information_schema.columns

3 Extract relationships

FK constraints

4 Store

df_schema_tables

df_schema_columns

df_schema_relationships

---

## 1.3 Embedding Pipeline

Job Name:

df_ai_embedding_generate

Schedule:

Weekly

Steps:

1 Load schema docs

2 Load glossary docs

3 Load templates

4 Generate embeddings

5 Store in:

df_ai_embeddings

---

## 1.4 Template Training Pipeline

Job Name:

df_ai_template_train

Schedule:

Weekly

Sources:

Templates

Approved SQL

Fusion queries

---

## 1.5 Query Learning Pipeline

Job Name:

df_ai_query_learning

Schedule:

Monthly

Sources:

Approved query history

---

## 1.6 Validation Pipeline

Job Name:

df_ai_validation_suite

Schedule:

Weekly

Tests:

100 test questions

Expected SQL

Success rate

---

# 2 Embedding Generators

## 2.1 Embedding Models

Recommended:

text-embedding-3-large

Alternative:

local embeddings

---

## 2.2 Embedding Generator Job

Job:

df_ai_embedding_generate

Input:

Schema docs

Templates

Glossary

Output:

df_ai_embeddings

---

## 2.3 Embedding Metadata

Metadata fields:

table_name

module

system

sensitivity

---

# 3 Oracle Fusion Schema Training Pack

## 3.1 Modules

AR

AP

GL

PO

HCM

SCM

---

## 3.2 Core Tables

HZ_PARTIES

HZ_CUST_ACCOUNTS

PO_HEADERS_ALL

PO_LINES_ALL

PER_ALL_PEOPLE_F

GL_CODE_COMBINATIONS

---

## 3.3 Fusion Glossary

BU = Business Unit

Ledger = Accounting Ledger

TRN = Tax Registration Number

Supplier = Vendor

---

## 3.4 Fusion Templates

Find customers missing TRN

Find suppliers without tax ID

Find duplicate customers

---

# 4 Performance Tuning

## 4.1 Vector Index

IVFFlat

lists=100

---

## 4.2 Query Limits

Default limit

5000 rows

---

## 4.3 Caching

Cache schema

Cache embeddings

Cache results

---

## 4.4 Parallelism

Multiple workers

---

# 5 Multi-Tenant Architecture

## 5.1 Tenant Isolation

tenant_id column required.

Tables:

df_ai_embeddings

df_ai_queries

df_ai_training

---

## 5.2 Tenant Schema

Option 1

Shared schema

tenant_id filter

Option 2

Separate schema

---

## 5.3 Tenant Training

Each tenant trained separately.

---

## 5.4 Tenant Security

RBAC per tenant.

---

# 6 Production Targets

Accuracy

>85%

SQL generation

<3 sec

Retrieval

<300ms

---

# 7 Final Architecture

User

→ DFMiner

→ AI Engine

→ DB

---

