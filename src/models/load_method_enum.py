"""
Load Method enumeration for Oracle Fusion and other ERP systems.
This defines all supported data load methods.
"""

from enum import Enum


class LoadMethod(str, Enum):
    """
    Load methods supported by various ERP systems.
    
    Oracle Fusion primarily uses:
    - FBDI: File-Based Data Import (Excel templates)
    - ADFDI: ADF Desktop Integration (Excel plugin)
    - REST_API: RESTful web services
    - SOAP: SOAP web services
    - HDL: HCM Data Loader (for HCM modules)
    - WEBADI: Web ADI (legacy)
    - DATA_IMPORT: Oracle Data Import
    
    Other ERPs may use:
    - LSMW: SAP Legacy System Migration Workbench
    - BAPI: SAP Business Application Programming Interface
    - IDOC: SAP Intermediate Document
    """
    
    # Oracle Fusion load methods
    FBDI = "FBDI"
    ADFDI = "ADFDI"
    REST_API = "REST_API"
    SOAP = "SOAP"
    HDL = "HDL"
    WEBADI = "WEBADI"
    DATA_IMPORT = "DATA_IMPORT"
    BICC = "BICC"  # BI Cloud Connector (extraction)
    
    # SAP load methods
    LSMW = "LSMW"
    BAPI = "BAPI"
    IDOC = "IDOC"
    
    # Generic methods
    CSV_IMPORT = "CSV_IMPORT"
    CUSTOM_API = "CUSTOM_API"
    MANUAL = "MANUAL"
