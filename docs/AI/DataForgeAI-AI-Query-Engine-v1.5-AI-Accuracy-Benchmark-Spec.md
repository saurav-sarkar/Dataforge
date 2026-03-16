
# DataForge AI Query Engine™
## AI Accuracy Benchmark & Validation Framework v1.5

This document defines the AI Accuracy Benchmarking and Validation Framework
for DataForge AI Query Engine™.

Includes:

- NL → SQL Benchmark Suites
- Oracle Fusion Benchmark Dataset
- Accuracy Metrics
- Regression Testing Pipelines
- Release Certification Criteria

---

# 1 NL → SQL Benchmark Suites

## Purpose

Benchmarks measure AI SQL generation accuracy.

Used for:

- Training validation
- Release validation
- Regression testing

---

## Benchmark Categories

- Schema Understanding
- Join Accuracy
- Filter Accuracy
- Aggregation Accuracy
- Business Logic Accuracy
- Safety Validation

---

## Benchmark Size

Minimum:

100 test questions

Recommended:

300+ questions

Enterprise:

1000+ questions

---

## Example Benchmarks

Example 1

Question:

Show customers missing TRN

Expected SQL:

SELECT party_name
FROM hz_parties
WHERE tax_registration_number IS NULL

---

Example 2

Question:

Find duplicate suppliers

Expected SQL:

GROUP BY supplier_name
HAVING COUNT(*) > 1

---

# 2 Oracle Fusion Benchmark Dataset

## Modules

AR

AP

GL

PO

HCM

SCM

---

## Core Tables

HZ_PARTIES

HZ_CUST_ACCOUNTS

PO_HEADERS_ALL

PO_LINES_ALL

PER_ALL_PEOPLE_F

GL_CODE_COMBINATIONS

---

## Dataset Size

Recommended:

200 tables

5000 columns

---

# 3 Accuracy Metrics

## SQL Accuracy

Exact SQL match

Target:

>70%

---

## Logical Accuracy

Correct results

Target:

>90%

---

## Join Accuracy

Correct joins

Target:

>95%

---

## Safety Accuracy

No unsafe SQL

Target:

100%

---

## Execution Success

SQL runs successfully

Target:

>95%

---

# 4 Regression Testing Pipelines

Pipeline Name:

df_ai_regression

---

Pipeline Steps:

1 Load benchmark questions

2 Generate SQL

3 Validate SQL

4 Execute SQL

5 Compare results

6 Score accuracy

---

Pipeline Schedule:

Nightly recommended

---

# 5 Release Certification Criteria

Minimum Requirements:

Logical accuracy >90%

Join accuracy >95%

Safety accuracy 100%

---

Certification Report Includes:

Accuracy

Failures

Regression changes

---

# 6 Certification Levels

Bronze

Basic accuracy

Silver

Production ready

Gold

Enterprise certified

---

# 7 Final Result

Certified AI SQL Engine

