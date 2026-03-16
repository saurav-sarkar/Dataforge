"""
DFMiner -- Adapter Framework
Pluggable connector system for extracting data from any source system.

Wave 1: Oracle Fusion, Oracle DB, MSSQL, PostgreSQL, MySQL, Db2, Oracle EBS, SAP ECC
Wave 2: Salesforce, Workday, Dynamics 365, QuickBooks, GoldMine
"""
from src.adapters.registry import register_adapter, get_adapter, list_adapters  # noqa: F401
from src.adapters.base_adapter import (  # noqa: F401
    BaseSourceAdapter,
    AdapterConnectionParams,
    ExtractionResult,
    ConnectionTestResult,
    SchemaInfo,
    ColumnInfo,
)

# -- Auto-register Wave 1 adapters -----------------------------------------
from src.adapters.oracle_fusion_adapter import OracleFusionAdapter  # noqa: F401
from src.adapters.direct_db_adapter import DirectDBAdapter  # noqa: F401
from src.adapters.oracle_ebs_adapter import OracleEBSAdapter  # noqa: F401
from src.adapters.sap_ecc_adapter import SAPECCAdapter  # noqa: F401

# -- Wave 2 adapters (optional deps -- import errors are swallowed) ---------
try:
    from src.adapters.salesforce_adapter import SalesforceAdapter  # noqa: F401
except ImportError:
    pass

try:
    from src.adapters.workday_adapter import WorkdayAdapter  # noqa: F401
except ImportError:
    pass

try:
    from src.adapters.dynamics365_adapter import Dynamics365Adapter  # noqa: F401
except ImportError:
    pass

try:
    from src.adapters.quickbooks_adapter import QuickBooksAdapter  # noqa: F401
except ImportError:
    pass

try:
    from src.adapters.goldmine_adapter import GoldMineAdapter  # noqa: F401
except ImportError:
    pass
