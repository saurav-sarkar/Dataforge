
# DataForge AI Query Engine™
## Engineering Guide v1.2 (Production Grade)

This document is the **production engineering guide** for integrating and operating the
**DataForge AI Query Engine™** within the DataForge DFMiner ecosystem.

This guide intentionally **excludes installation and developer setup** and focuses on:

- System integration
- Training pipelines
- Schema embedding
- Vanna configuration
- Production deployment
- Operations
- Governance
- Use cases

---

# 1. System Integration with DataForge

## 1.1 Architecture Integration

The AI Query Engine runs as a microservice:

User → DFMiner UI → DF Backend → AI Query Engine → PostgreSQL / Fusion

Core integration:

DFMiner Backend calls:

POST /api/ai/generate-sql

POST /api/ai/execute

POST /api/ai/explain

---

## 1.2 DFMiner Executor Integration

AI Query Engine should delegate execution to DFMiner.

Environment variable:

DFM_EXECUTOR_URL=http://df-backend/api/dfminer/execute

Flow:

1 User asks question
2 SQL generated
3 SQL validated
4 SQL sent to executor
5 Results returned

Benefits:

- Centralized logging
- Existing security
- Existing limits

---

## 1.3 RBAC Integration

Required Permissions:

dfminer.ai.query

dfminer.ai.execute

dfminer.ai.train

dfminer.ai.approve

---

## 1.4 Audit Logging Integration

Every operation must log:

User
Question
SQL
Execution time
Rows returned

Table:

dfminer_audit_log

---

# 2. Schema Training Pipeline

## 2.1 Training Sources

Training sources include:

Database schema
Column metadata
Relationships
Data dictionary
Business glossary
Templates
Query history

---

## 2.2 Schema Extraction

Extract tables:

SELECT table_name
FROM information_schema.tables

Extract columns:

SELECT table_name,column_name,data_type
FROM information_schema.columns

---

## 2.3 Normalization

Normalize names:

HZ_PARTIES → Customer Parties

TRN → Tax Registration Number

---

## 2.4 Training Storage

Tables:

df_schema_tables

df_schema_columns

df_schema_relationships

df_ai_embeddings

---

# 3. Schema Embedding Strategy

## 3.1 Document Types

Table Documents

Contain:

Table name
Description
Keys
Relationships

Example:

HZ_PARTIES

Customer master table.

Primary Key:

PARTY_ID

---

Column Documents

Example:

PARTY_NAME

Customer Name

---

Relationship Documents

Example:

HZ_PARTIES → HZ_CUST_ACCOUNTS

PARTY_ID join

---

Template Documents

Example:

Find customers missing TRN

---

Glossary Documents

Example:

TRN = Tax Registration Number

---

## 3.2 Chunking Strategy

Recommended sizes:

Table docs 300 tokens

Column docs 100 tokens

Template docs 400 tokens

---

## 3.3 Embedding Table

df_ai_embeddings

Columns:

id

doc_type

doc_id

text

embedding

metadata

---

## 3.4 Retrieval Strategy

Hybrid retrieval:

Vector similarity

Keyword matching

RBAC filtering

Top 10 documents returned

---

# 4. Vanna Configuration

## 4.1 Engine Modes

mock

openai

azure_openai

ollama

---

## 4.2 Production Recommendation

Preferred:

Vanna + OpenAI

or

Vanna + Local LLM

---

## 4.3 Training Commands

Train schema

Train templates

Train queries

---

# 5. Training Operations

## 5.1 Scheduled Training

Weekly schema retraining.

Monthly template retraining.

---

## 5.2 Event Training

Schema change

New templates

New modules

---

## 5.3 Model Versioning

Tables:

df_ai_model_versions

df_ai_training_runs

---

# 6. Production Deployment

## 6.1 Deployment Model

Containers:

df-backend

df-ai-query

postgres

pgvector

---

## 6.2 Environment Separation

DEV

SIT

UAT

PROD

---

## 6.3 Production Requirements

Dedicated read replica recommended.

Read-only DB user.

---

## 6.4 Performance Targets

SQL generation <3 sec

Retrieval <300 ms

Execution existing limits

---

# 7. Monitoring

## 7.1 Metrics

Queries per day

Success rate

SQL errors

Execution time

---

## 7.2 Logging

Log:

Generated SQL

Execution SQL

Errors

---

# 8. Operations

## 8.1 Retraining

Monthly retraining recommended.

---

## 8.2 Backup

Backup tables:

df_ai_embeddings

df_ai_training_runs

df_ai_queries

---

## 8.3 Troubleshooting

Poor SQL generation:

Check schema training.

Check embeddings.

Check templates.

---

# 9. Governance

## 9.1 Training Approval

Only approved training allowed.

---

## 9.2 Template Approval

Steward approval required.

---

## 9.3 Query Approval

High impact queries require approval.

---

# 10. Example Use Cases

## 10.1 Oracle Fusion

Missing TRN

Supplier duplicates

Customer validation

---

## 10.2 Data Conversion

Missing mandatory fields

Duplicate records

Invalid references

---

## 11. Future Extensions

Auto profiling

Auto rules

Auto dashboards

---

# 12. Final Result

DataForge AI Query Engine™ provides:

Natural Language SQL

Safe Execution

Explainable Queries

Continuous Learning

Enterprise Governance

