"""
DataForge AI - OSM Validation Celery Task (PRODUCTION)
Background task for address validation and geocoding enrichment

MERGED VERSION (2026-01-22):
- Uses MinIO for result storage (fixes database connection issue in workers)
- Preserves sophisticated validation logic from original implementation
- Includes: PO Box detection, Suite/Unit preservation, Address cleaning
- Includes: AddressColumnDetector with fuzzy matching and multiple address sets

Location: src/workers/tasks/address_enrichment/osm_validation_tasks.py
"""
import time
import re
import json
import requests
import statistics
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from io import BytesIO
import pandas as pd
from celery import Task

from src.workers.celery_app import celery_app
from src.core.logging import get_logger

# Try to import fuzzywuzzy, fall back to basic matching if not available
try:
    from fuzzywuzzy import fuzz
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False

logger = get_logger(__name__)


# ============================================================================
# CONSTANTS
# ============================================================================

OSM_NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSM_USER_AGENT = "DataForgeAI/1.0 (Enterprise Data Platform)"
OSM_RATE_LIMIT_SECONDS = 1.1  # Slightly over 1 second to be safe

# MinIO paths - use existing bucket with prefixes (no new bucket creation needed)
# Results stored in: dataforge-files/osm-results/{execution_id}/results.json
OSM_RESULTS_PREFIX = "osm-results"


# ============================================================================
# MinIO HELPER FUNCTIONS
# ============================================================================

def _get_minio_client():
    """Get MinIO client instance."""
    from services.minio_service import MinIOService
    return MinIOService()


def _save_results_to_minio(minio_service, execution_id: str, results: Dict[str, Any]):
    """
    Save validation results to MinIO as JSON.
    
    Uses the existing bucket (dataforge-files) with osm-results/ prefix
    to avoid bucket creation issues in containerized environments.
    """
    try:
        # Use the service's configured bucket (dataforge-files)
        bucket_name = minio_service.bucket_name
        object_path = f"{OSM_RESULTS_PREFIX}/{execution_id}/results.json"
        
        json_data = json.dumps(results, indent=2, default=str)
        json_bytes = json_data.encode('utf-8')
        
        minio_service.client.put_object(
            bucket_name,
            object_path,
            BytesIO(json_bytes),
            length=len(json_bytes),
            content_type="application/json"
        )
        
        logger.info(f"Saved results to MinIO: {bucket_name}/{object_path}")
        
    except Exception as e:
        logger.error(f"Failed to save results to MinIO: {e}")
        raise


# ============================================================================
# OSM NOMINATIM VALIDATOR - Production Implementation
# ============================================================================

class OSMNominatimValidator:
    """
    OpenStreetMap Nominatim-based address validator
    FREE - No API key required
    Rate limit: 1 request per second (ENFORCED)
    
    Features:
    - PO Box detection (OSM can't geocode PO Boxes)
    - Suite/Unit number cleanup (improves geocoding success)
    - Proper rate limiting
    """
    
    def __init__(self, rate_limit: float = 1.0):
        self.base_url = OSM_NOMINATIM_URL
        self.rate_limit_delay = 1.0 / rate_limit
        self.last_request_time = 0
        self.validator_name = "OSM_Nominatim"
        self.request_count = 0
        
    def validate(self, address_data: Dict, country_filter: str = "US") -> Dict:
        """
        Validate address using OSM Nominatim
        
        Args:
            address_data: {
                'address1': str,
                'address2': str (optional),
                'city': str,
                'state': str,
                'zip': str,
                'country': str
            }
            country_filter: ISO country code (default: US)
        
        Returns:
            {
                'success': bool,
                'validated_address': {...},
                'confidence_score': float (0-100),
                'validation_source': str,
                'metadata': {...},
                'error': Optional[str],
                'api_time_ms': float
            }
        """
        api_start = time.time()
        
        # Check if this is a PO Box
        is_po_box, po_box_info = self._detect_po_box(address_data)
        
        if is_po_box:
            result = self._handle_po_box(address_data, po_box_info)
            result['api_time_ms'] = 0
            result['from_cache'] = False
            return result
        
        # Extract suite info BEFORE cleaning (to preserve for output)
        original_address1 = address_data.get('address1', '') or ''
        suite_number, suite_type = self._extract_suite_info(original_address1)
        
        # Clean address for better geocoding
        cleaned_address = self._clean_address_for_geocoding(original_address1)
        
        # Build search query
        query_data = address_data.copy()
        query_data['address1'] = cleaned_address
        query = self._build_query(query_data)
        
        # Query Nominatim with rate limiting
        osm_result = self._query_nominatim(query, address_data, country_filter)
        
        api_time_ms = (time.time() - api_start) * 1000
        
        if not osm_result['success']:
            osm_result['api_time_ms'] = api_time_ms
            osm_result['from_cache'] = False
            return osm_result
        
        # Calculate confidence
        confidence = self._calculate_confidence(address_data, osm_result)
        
        # Build validated address from OSM components
        validated_address1 = self._build_validated_address(osm_result)
        
        # Re-add suite information to validated address
        if suite_number and suite_type:
            if suite_type == '#':
                validated_address1 = f"{validated_address1} #{suite_number}"
            else:
                validated_address1 = f"{validated_address1} {suite_type} {suite_number}"
        
        return {
            'success': True,
            'validated_address': {
                'address1': validated_address1,
                'address2': address_data.get('address2', ''),
                'city': osm_result.get('city', ''),
                'state': osm_result.get('state', ''),
                'zip': osm_result.get('postcode', ''),
                'country': osm_result.get('country', country_filter),
                'latitude': float(osm_result.get('lat')) if osm_result.get('lat') else None,
                'longitude': float(osm_result.get('lon')) if osm_result.get('lon') else None
            },
            'confidence_score': confidence,
            'validation_source': self.validator_name,
            'match_type': 'exact' if confidence >= 80 else 'partial',
            'metadata': {
                'osm_place_id': osm_result.get('place_id'),
                'osm_type': osm_result.get('type'),
                'osm_class': osm_result.get('class'),
                'osm_display_name': osm_result.get('display_name'),
                'osm_house_number': osm_result.get('house_number'),
                'osm_road': osm_result.get('road'),
                'has_geocoding': bool(osm_result.get('lat') and osm_result.get('lon')),
                'is_po_box': False,
                'address_cleaned': cleaned_address != original_address1,
                'suite_preserved': bool(suite_number),
                'suite_info': f"{suite_type} {suite_number}" if suite_number else None
            },
            'api_time_ms': api_time_ms,
            'from_cache': False,
            'error': None
        }
    
    def _detect_po_box(self, address_data: Dict) -> Tuple[bool, Dict]:
        """Detect if address is a PO Box"""
        address1 = (address_data.get('address1') or '').upper()
        address2 = (address_data.get('address2') or '').upper()
        
        po_box_patterns = [
            r'\bP\.?\s*O\.?\s*BOX\b',
            r'\bPOB\b',
            r'\bPOST\s+OFFICE\s+BOX\b',
            r'\bBOX\s+\d+\b',
        ]
        
        for pattern in po_box_patterns:
            if re.search(pattern, address1):
                box_number = re.search(r'(?:BOX|POB)\s+(\d+)', address1)
                return True, {
                    'po_box_number': box_number.group(1) if box_number else None,
                    'full_address': address1
                }
            if re.search(pattern, address2):
                box_number = re.search(r'(?:BOX|POB)\s+(\d+)', address2)
                return True, {
                    'po_box_number': box_number.group(1) if box_number else None,
                    'full_address': address2
                }
        
        return False, {}
    
    def _handle_po_box(self, address_data: Dict, po_box_info: Dict) -> Dict:
        """Handle PO Box addresses (OSM can't geocode these)"""
        return {
            'success': False,
            'error': 'PO Box addresses cannot be geocoded',
            'validated_address': {
                'address1': address_data.get('address1', ''),
                'address2': address_data.get('address2', ''),
                'city': address_data.get('city', ''),
                'state': address_data.get('state', ''),
                'zip': address_data.get('zip', ''),
                'country': address_data.get('country', 'US'),
                'latitude': None,
                'longitude': None
            },
            'confidence_score': 0,
            'validation_source': self.validator_name,
            'match_type': 'po_box',
            'metadata': {
                'is_po_box': True,
                'po_box_number': po_box_info.get('po_box_number'),
                'has_geocoding': False,
            },
            'error': 'PO Box - cannot geocode'
        }
    
    def _extract_suite_info(self, address: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract suite/unit information from address"""
        suite_patterns = [
            r'\b(SUITE|STE|UNIT|APT|APARTMENT|#)\s*([A-Z0-9-]+)\b',
            r'\b(SUITE|STE|UNIT|APT|APARTMENT)\s+([A-Z0-9-]+)\b',
            r'#\s*([A-Z0-9-]+)\b',
        ]
        
        address_upper = address.upper()
        
        for pattern in suite_patterns:
            match = re.search(pattern, address_upper)
            if match:
                if pattern.startswith('#'):
                    return match.group(1), '#'
                else:
                    return match.group(2), match.group(1)
        
        return None, None
    
    def _clean_address_for_geocoding(self, address: str) -> str:
        """Remove suite/unit info for better geocoding results"""
        patterns_to_remove = [
            r'\b(SUITE|STE|UNIT|APT|APARTMENT)\s*[A-Z0-9-]+\b',
            r'#\s*[A-Z0-9-]+\b',
        ]
        
        cleaned = address
        for pattern in patterns_to_remove:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        # Clean up extra spaces and commas
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = re.sub(r',\s*,', ',', cleaned)
        cleaned = cleaned.strip(' ,')
        
        return cleaned
    
    def _build_query(self, address_data: Dict) -> str:
        """Build search query string from address components"""
        parts = []
        
        if address_data.get('address1'):
            parts.append(address_data['address1'])
        if address_data.get('city'):
            parts.append(address_data['city'])
        if address_data.get('state'):
            parts.append(address_data['state'])
        if address_data.get('zip'):
            parts.append(address_data['zip'])
        if address_data.get('country'):
            parts.append(address_data['country'])
        
        return ', '.join(parts)
    
    def _query_nominatim(self, query: str, original_address: Dict, country_filter: str) -> Dict:
        """Query OSM Nominatim with rate limiting"""
        # Rate limiting
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        
        self.last_request_time = time.time()
        self.request_count += 1
        
        try:
            params = {
                'q': query,
                'format': 'json',
                'addressdetails': 1,
                'limit': 1,
            }
            
            if country_filter:
                params['countrycodes'] = country_filter.lower()
            
            headers = {
                'User-Agent': OSM_USER_AGENT,
            }
            
            response = requests.get(
                self.base_url,
                params=params,
                headers=headers,
                timeout=10
            )
            
            if response.status_code != 200:
                return {
                    'success': False,
                    'error': f'API returned status {response.status_code}'
                }
            
            data = response.json()
            
            if not data or len(data) == 0:
                return {
                    'success': False,
                    'error': 'No results found'
                }
            
            result = data[0]
            address_details = result.get('address', {})
            
            return {
                'success': True,
                'lat': result.get('lat'),
                'lon': result.get('lon'),
                'place_id': result.get('place_id'),
                'type': result.get('type'),
                'class': result.get('class'),
                'display_name': result.get('display_name'),
                'house_number': address_details.get('house_number'),
                'road': address_details.get('road'),
                'city': (
                    address_details.get('city') or 
                    address_details.get('town') or 
                    address_details.get('village') or
                    address_details.get('municipality')
                ),
                'state': address_details.get('state'),
                'postcode': address_details.get('postcode'),
                'country': address_details.get('country'),
                'importance': result.get('importance', 0.5),
            }
            
        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': 'Request timeout'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _calculate_confidence(self, original: Dict, osm_result: Dict) -> float:
        """Calculate confidence score based on match quality"""
        base_confidence = float(osm_result.get('importance', 0.5)) * 100
        
        # Boost confidence if key components match
        boosts = 0
        
        # City match
        original_city = (original.get('city') or '').lower()
        osm_city = (osm_result.get('city') or '').lower()
        if original_city and osm_city and original_city in osm_city:
            boosts += 10
        
        # State match
        original_state = (original.get('state') or '').lower()
        osm_state = (osm_result.get('state') or '').lower()
        if original_state and osm_state:
            if original_state == osm_state or original_state in osm_state:
                boosts += 10
        
        # ZIP match
        original_zip = (original.get('zip') or '').replace('-', '')[:5]
        osm_zip = (osm_result.get('postcode') or '').replace('-', '')[:5]
        if original_zip and osm_zip and original_zip == osm_zip:
            boosts += 15
        
        # House number present
        if osm_result.get('house_number'):
            boosts += 10
        
        confidence = min(100, base_confidence + boosts)
        return round(confidence, 1)
    
    def _build_validated_address(self, osm_result: Dict) -> str:
        """Build validated address string from OSM components"""
        parts = []
        
        if osm_result.get('house_number'):
            parts.append(osm_result['house_number'])
        
        if osm_result.get('road'):
            parts.append(osm_result['road'])
        
        return ' '.join(parts) if parts else ''


# ============================================================================
# ADDRESS COLUMN DETECTOR - FIXED VERSION (2026-01-25)
# ============================================================================
# CHANGES:
# 1. Requires COMPLETE address sets (address1+city+state+zip)
# 2. Validates content actually looks like addresses
# 3. Supports explicit column mapping from API
# 4. Configurable strictness levels (strict/moderate/loose)
# 5. Excludes columns that don't contain address data
# ============================================================================

class AddressColumnDetector:
    """
    Detect address columns in DataFrames with improved accuracy.
    
    FIXED (2026-01-25):
    - Strict mode requires address1+city+state+zip
    - Content validation checks if data looks like addresses
    - Supports explicit column mapping from API
    
    Supports three detection modes:
    - 'strict': Requires address1+city+state+zip with matching prefixes (recommended)
    - 'moderate': Requires address1+city+(state OR zip)  
    - 'loose': Any columns matching address patterns (legacy, may have false positives)
    """
    
    # Column patterns for address fields (more specific)
    FIELD_PATTERNS = {
        'address1': [
            r'^address[_\s]?1',
            r'^street[_\s]?address',
            r'^address[_\s]?line[_\s]?1',
            r'^addr1$',
            r'^street1$',
            r'^address$',
        ],
        'address2': [
            r'^address[_\s]?2',
            r'^address[_\s]?line[_\s]?2',
            r'^addr2$',
            r'^street2$',
        ],
        'city': [
            r'^city$',
            r'^town$',
            r'^municipality$',
            r'^locality$',
        ],
        'state': [
            r'^state$',
            r'^province$',
            r'^region$',
            r'^state[_\s]?code$',
            r'^st$',
        ],
        'zip': [
            r'^zip$',
            r'^zip[_\s]?code$',
            r'^postal$',
            r'^postal[_\s]?code$',
            r'^postcode$',
        ],
        'country': [
            r'^country$',
            r'^country[_\s]?code$',
            r'^nation$',
            r'^ctry$',
        ],
    }
    
    # Common prefixes for address sets (used for grouping related columns)
    ADDRESS_SET_PREFIXES = [
        '',  # No prefix (e.g., address1, city, state)
        'ship_to', 'shipto', 'shipping',
        'bill_to', 'billto', 'billing',
        'home', 'permanent', 'mailing',
        'primary', 'secondary', 'alternate',
        'customer', 'vendor', 'supplier',
    ]
    
    # Patterns that should EXCLUDE columns from address detection
    EXCLUDE_PATTERNS = [
        r'email',
        r'e-mail',
        r'web',
        r'url',
        r'phone',
        r'fax',
        r'contact',
        r'person',
        r'type$',  # Ends with 'type'
        r'method',
        r'_id$',   # Ends with '_id'
        r'number$',
        r'name$',  # Ends with 'name' (company name, contact name)
    ]
    
    def __init__(self, strictness: str = 'strict', fuzzy_threshold: int = 80):
        """
        Initialize detector with strictness level.
        
        Args:
            strictness: 'strict', 'moderate', or 'loose'
            fuzzy_threshold: Minimum fuzzy match score (only used in loose mode)
        """
        self.strictness = strictness
        self.fuzzy_threshold = fuzzy_threshold
    
    def detect_address_sets(
        self, 
        df: pd.DataFrame,
        explicit_columns: Optional[List[Dict[str, Any]]] = None,
        auto_detect: bool = True
    ) -> List[Dict[str, str]]:
        """
        Detect all address sets in a DataFrame.
        
        Args:
            df: DataFrame to analyze
            explicit_columns: List of explicit column mappings from API
            auto_detect: Whether to auto-detect if no explicit columns
            
        Returns:
            List of dicts, each mapping field names to column names
            Example: [
                {'address1': 'address1_original', 'city': 'city_original', ...},
            ]
        """
        detected_sets = []
        
        # 1. First, use explicit column mappings if provided
        if explicit_columns:
            for col_map in explicit_columns:
                validated = self._validate_explicit_columns(df, col_map)
                if validated:
                    detected_sets.append(validated)
                    logger.info(f"Using explicit column mapping: {validated}")
            
            if detected_sets and not auto_detect:
                return detected_sets
        
        # 2. Auto-detect column sets if enabled
        if auto_detect:
            auto_detected = self._auto_detect_columns(df)
            
            # Merge with explicit, avoiding duplicates
            for auto_set in auto_detected:
                if not self._is_duplicate_set(auto_set, detected_sets):
                    detected_sets.append(auto_set)
        
        logger.info(f"Total address sets detected: {len(detected_sets)}")
        return detected_sets
    
    def _validate_explicit_columns(
        self,
        df: pd.DataFrame,
        col_map: Dict[str, Any]
    ) -> Optional[Dict[str, str]]:
        """Validate that explicit column mapping exists in DataFrame."""
        required = ['address1', 'city', 'state', 'zip']
        optional = ['address2', 'country', 'output_prefix']
        
        result = {}
        
        # Check required columns exist
        for field in required:
            col_name = col_map.get(field)
            if not col_name:
                logger.warning(f"Missing required field '{field}' in column mapping")
                return None
            if col_name not in df.columns:
                logger.warning(f"Column '{col_name}' for '{field}' not found in DataFrame")
                return None
            result[field] = col_name
        
        # Check optional columns
        for field in optional:
            col_name = col_map.get(field)
            if col_name and col_name in df.columns:
                result[field] = col_name
        
        return result
    
    def _auto_detect_columns(self, df: pd.DataFrame) -> List[Dict[str, str]]:
        """Auto-detect address column sets based on naming patterns."""
        columns = list(df.columns)
        detected_sets = []
        used_columns = set()
        
        # Find all potential address1 columns
        address1_cols = self._find_address1_columns(columns)
        
        for addr1_col in address1_cols:
            # Skip if already used
            if addr1_col in used_columns:
                continue
            
            # Skip if matches exclusion patterns
            if self._matches_exclusion(addr1_col):
                logger.debug(f"Skipping '{addr1_col}' - matches exclusion pattern")
                continue
            
            # Extract prefix (e.g., "shipto_address1" -> "shipto_")
            prefix = self._extract_prefix(addr1_col)
            suffix = self._extract_suffix(addr1_col)
            
            # Find matching columns with same prefix/suffix
            address_set = self._find_address_set(columns, prefix, suffix, addr1_col)
            
            if address_set:
                # Validate based on strictness
                if self._validate_address_set(address_set, df):
                    detected_sets.append(address_set)
                    # Mark columns as used
                    for col in address_set.values():
                        if isinstance(col, str):
                            used_columns.add(col)
                    logger.info(f"Detected address set: {address_set}")
        
        return detected_sets
    
    def _find_address1_columns(self, columns: List[str]) -> List[str]:
        """Find columns that could be address line 1."""
        matches = []
        
        for col in columns:
            col_lower = col.lower()
            
            # Skip if matches exclusion pattern
            if self._matches_exclusion(col):
                continue
            
            # Check each address1 pattern
            for pattern in self.FIELD_PATTERNS['address1']:
                # Remove common prefixes for matching
                for prefix in ['', 'shipto_', 'ship_to_', 'billto_', 'bill_to_', 
                              'primary_', 'secondary_', 'home_', 'mailing_']:
                    test_col = col_lower
                    if col_lower.startswith(prefix) and prefix:
                        test_col = col_lower[len(prefix):]
                    
                    # Also check for suffixes like '_original'
                    for suffix in ['', '_original', '_orig', '_clean', '_cleaned']:
                        check_col = test_col
                        if check_col.endswith(suffix) and suffix:
                            check_col = check_col[:-len(suffix)]
                        
                        if re.match(pattern, check_col, re.IGNORECASE):
                            matches.append(col)
                            break
                    else:
                        continue
                    break
                else:
                    continue
                break
        
        return matches
    
    def _find_address_set(
        self,
        columns: List[str],
        prefix: str,
        suffix: str,
        addr1_col: str
    ) -> Optional[Dict[str, str]]:
        """Find a complete address set with matching prefix/suffix."""
        address_set = {'address1': addr1_col}
        
        # Find other components with same prefix/suffix pattern
        for field_name, patterns in self.FIELD_PATTERNS.items():
            if field_name == 'address1':
                continue  # Already have this
            
            best_match = self._find_matching_column(
                columns, patterns, prefix, suffix, field_name
            )
            
            if best_match:
                address_set[field_name] = best_match
        
        return address_set
    
    def _find_matching_column(
        self,
        columns: List[str],
        patterns: List[str],
        prefix: str,
        suffix: str,
        field_name: str
    ) -> Optional[str]:
        """Find a column matching the pattern with given prefix/suffix."""
        for col in columns:
            col_lower = col.lower()
            
            # Skip if matches exclusion
            if self._matches_exclusion(col):
                continue
            
            # Build expected column name variations
            for pattern in patterns:
                # Clean the pattern (remove regex markers)
                clean_pattern = pattern.replace('^', '').replace('$', '').replace('[_\\s]?', '_')
                
                # Expected variations
                expected = [
                    f"{prefix}{clean_pattern}{suffix}",
                    f"{prefix}{clean_pattern}",
                    f"{clean_pattern}{suffix}",
                    clean_pattern,
                ]
                
                for expected_name in expected:
                    if col_lower == expected_name.lower():
                        return col
                    # Also try with underscores replaced by other separators
                    if col_lower == expected_name.lower().replace('_', ''):
                        return col
                    if col_lower == expected_name.lower().replace('_', ' '):
                        return col
        
        return None
    
    def _validate_address_set(
        self,
        address_set: Dict[str, str],
        df: pd.DataFrame
    ) -> bool:
        """Validate address set based on strictness level."""
        has_address1 = 'address1' in address_set and address_set['address1']
        has_city = 'city' in address_set and address_set['city']
        has_state = 'state' in address_set and address_set['state']
        has_zip = 'zip' in address_set and address_set['zip']
        
        # Check field requirements based on strictness
        if self.strictness == 'strict':
            # Require all four core fields
            if not (has_address1 and has_city and has_state and has_zip):
                logger.debug(f"Strict validation failed: missing required fields in {address_set}")
                return False
        
        elif self.strictness == 'moderate':
            # Require address1, city, and either state or zip
            if not (has_address1 and has_city and (has_state or has_zip)):
                logger.debug(f"Moderate validation failed: {address_set}")
                return False
        
        elif self.strictness == 'loose':
            # Just require address1
            if not has_address1:
                return False
        
        # Validate actual content looks like addresses
        return self._validate_address_content(df, address_set)
    
    def _validate_address_content(
        self,
        df: pd.DataFrame,
        address_set: Dict[str, str]
    ) -> bool:
        """Validate that columns actually contain address-like data."""
        addr1_col = address_set.get('address1')
        if not addr1_col or addr1_col not in df.columns:
            return False
        
        # Get non-null values
        addr_values = df[addr1_col].dropna().astype(str)
        if len(addr_values) == 0:
            logger.debug(f"Column '{addr1_col}' has no data")
            return False
        
        # Sample up to 10 values
        sample = addr_values.head(10)
        
        # Count how many look like addresses (contain numbers or street keywords)
        address_like = 0
        street_patterns = [
            r'\d+',  # Contains numbers (street numbers)
            r'\b(st|street|ave|avenue|rd|road|blvd|boulevard|dr|drive|ln|lane|way|ct|court|pl|place|hwy|highway|pkwy|parkway)\b',
            r'\b(po\s*box|p\.?o\.?\s*box)\b',
            r'\b(suite|ste|apt|apartment|unit|#|floor|fl)\b',
        ]
        
        for val in sample:
            val_lower = val.lower()
            for pattern in street_patterns:
                if re.search(pattern, val_lower, re.IGNORECASE):
                    address_like += 1
                    break
        
        # At least 30% should look like addresses
        threshold = 0.3
        ratio = address_like / len(sample) if len(sample) > 0 else 0
        
        if ratio < threshold:
            logger.info(
                f"Content validation failed for '{addr1_col}': "
                f"only {ratio:.0%} of samples look like addresses"
            )
            return False
        
        logger.debug(f"Content validation passed for '{addr1_col}': {ratio:.0%} look like addresses")
        return True
    
    def _extract_prefix(self, column: str) -> str:
        """Extract prefix from column name (e.g., 'shipto_address1' -> 'shipto_')."""
        col_lower = column.lower()
        
        # Common address keywords to find
        keywords = ['address', 'addr', 'street']
        
        for keyword in keywords:
            idx = col_lower.find(keyword)
            if idx > 0:
                return column[:idx]
        
        return ''
    
    def _extract_suffix(self, column: str) -> str:
        """Extract suffix from column name (e.g., 'address1_original' -> '_original')."""
        col_lower = column.lower()
        
        # Common suffixes
        suffixes = ['_original', '_orig', '_clean', '_cleaned', '_raw', '_new']
        
        for suffix in suffixes:
            if col_lower.endswith(suffix):
                return suffix
        
        return ''
    
    def _matches_exclusion(self, column: str) -> bool:
        """Check if column matches exclusion patterns."""
        col_lower = column.lower()
        for pattern in self.EXCLUDE_PATTERNS:
            if re.search(pattern, col_lower, re.IGNORECASE):
                return True
        return False
    
    def _is_duplicate_set(
        self,
        new_set: Dict[str, str],
        existing_sets: List[Dict[str, str]]
    ) -> bool:
        """Check if address set is a duplicate of existing ones."""
        new_addr1 = new_set.get('address1')
        for existing in existing_sets:
            if existing.get('address1') == new_addr1:
                return True
        return False


# ============================================================================
# CELERY TASK - Production Implementation (MinIO-based storage)
# ============================================================================

@celery_app.task(
    bind=True,
    name='tasks.address_enrichment.osm_validate',
    queue='osm_validation',
    max_retries=3,
    default_retry_delay=60,
    soft_time_limit=1800,  # 30 minutes
    time_limit=2000,       # ~33 minutes hard limit
)
def osm_validate_task(
    self,
    file_id: str,
    country_filter: str = "US",
    source_file_stage: str = "cleaned",
    enable_caching: bool = True,
    priority: int = 5,
    # NEW: Column specification parameters (2026-01-25)
    address_columns: Optional[List[Dict[str, Any]]] = None,
    auto_detect_columns: bool = True,
    detection_strictness: str = "strict",
) -> Dict[str, Any]:
    """
    OSM Address Validation Task - Production Implementation
    
    Features:
    - PO Box detection and handling
    - Suite/Unit number preservation
    - Multiple address sets per row support
    - IMPROVED column detection with content validation (2026-01-25)
    - Results stored in MinIO (no database dependency)
    
    Args:
        file_id: UUID of the file to process
        country_filter: ISO country code to filter (default: "US")
        source_file_stage: Which stage to load from ("cleaned", "raw", "transformed")
        enable_caching: Whether to cache OSM responses
        priority: Task priority (1-10)
        address_columns: Explicit column mappings from API (optional)
        auto_detect_columns: Whether to auto-detect columns (default: True)
        detection_strictness: 'strict', 'moderate', or 'loose' (default: 'strict')
        
    Returns:
        Dict with execution results and MinIO paths
    """
    execution_id = self.request.id
    start_time = time.time()
    
    logger.info(
        f"🚀 Starting OSM validation task",
        extra={'extra_fields': {
            'execution_id': execution_id,
            'file_id': file_id,
            'country_filter': country_filter,
            'source_file_stage': source_file_stage
        }}
    )
    
    # Initialize tracking
    results_data = {
        'execution_id': execution_id,
        'file_id': file_id,
        'status': 'processing',
        'started_at': datetime.utcnow().isoformat(),
        'country_filter': country_filter,
        'source_file_stage': source_file_stage,
    }
    
    minio_service = None
    
    try:
        # ================================================================
        # 1. Initialize MinIO service
        # ================================================================
        minio_service = _get_minio_client()
        
        # Save initial status to MinIO (uses existing bucket with osm-results/ prefix)
        _save_results_to_minio(minio_service, execution_id, results_data)
        
        # ================================================================
        # 2. Load source file from MinIO
        # ================================================================
        load_start = time.time()
        
        # Determine source path based on stage
        if source_file_stage == "cleaned":
            source_prefix = f"cleaned/{file_id}"
        elif source_file_stage == "transformed":
            source_prefix = f"transformed/{file_id}"
        else:
            source_prefix = f"raw/{file_id}"
        
        # List files in the prefix
        objects = list(minio_service.client.list_objects(
            minio_service.bucket_name,
            prefix=source_prefix,
            recursive=True
        ))
        
        if not objects:
            raise ValueError(f"No files found in {source_prefix}")
        
        # Get the first file
        source_path = objects[0].object_name
        logger.info(f"Loading file from MinIO: {source_path}")
        
        # Download file
        response = minio_service.client.get_object(minio_service.bucket_name, source_path)
        file_data = BytesIO(response.read())
        response.close()
        response.release_conn()
        
        # Load DataFrame
        if source_path.endswith('.xlsx') or source_path.endswith('.xls'):
            df = pd.read_excel(file_data)
        elif source_path.endswith('.csv'):
            df = pd.read_csv(file_data)
        else:
            df = pd.read_excel(file_data)  # Default to Excel
        
        load_time = time.time() - load_start
        logger.info(f"Loaded {len(df)} rows in {load_time:.2f}s")
        
        results_data['total_rows'] = len(df)
        results_data['load_time_seconds'] = round(load_time, 2)
        self.update_state(state='PROGRESS', meta={'progress': 10, 'stage': 'file_loaded'})
        
        # ================================================================
        # 3. Detect address columns (FIXED: 2026-01-25)
        # ================================================================
        detection_start = time.time()
        
        # Use strict detection by default to avoid false positives
        column_detector = AddressColumnDetector(
            strictness=detection_strictness,
            fuzzy_threshold=80
        )
        
        # Pass explicit columns and auto_detect flag
        address_sets = column_detector.detect_address_sets(
            df,
            explicit_columns=address_columns,
            auto_detect=auto_detect_columns
        )
        
        detection_time = time.time() - detection_start
        
        logger.info(
            f"Detected {len(address_sets)} address set(s)",
            extra={'extra_fields': {
                'address_sets': address_sets,
                'detection_strictness': detection_strictness,
                'explicit_columns_provided': address_columns is not None,
                'auto_detect_enabled': auto_detect_columns
            }}
        )
        
        results_data['detected_address_sets'] = address_sets
        results_data['detection_time_seconds'] = round(detection_time, 2)
        
        if not address_sets:
            raise ValueError("No address columns detected in file")
        
        self.update_state(state='PROGRESS', meta={'progress': 15, 'stage': 'columns_detected'})
        
        # ================================================================
        # 4. Initialize validator
        # ================================================================
        validator = OSMNominatimValidator(rate_limit=1.0)
        
        # ================================================================
        # 5. Validate addresses
        # ================================================================
        validation_start = time.time()
        
        # Tracking metrics
        addresses_validated = 0
        addresses_failed = 0
        po_box_count = 0
        api_calls = 0
        cache_hits = 0
        cache_misses = 0
        api_times = []
        confidences = []
        per_address_timing = []
        validation_results = []
        
        # Process each address set
        for set_idx, address_set in enumerate(address_sets):
            set_prefix = f"set{set_idx + 1}_" if len(address_sets) > 1 else ""
            
            # Add enrichment columns for this set
            df[f'{set_prefix}osm_validated'] = False
            df[f'{set_prefix}osm_lat'] = None
            df[f'{set_prefix}osm_lon'] = None
            df[f'{set_prefix}osm_confidence'] = 0
            df[f'{set_prefix}osm_match_type'] = None
            df[f'{set_prefix}osm_display_name'] = None
            df[f'{set_prefix}osm_error'] = None
            df[f'{set_prefix}osm_is_po_box'] = False
            
            # Process each row
            total_addresses = len(df)
            
            for idx, row in df.iterrows():
                row_start = time.time()
                
                # Build address data dict
                address_data = {}
                for field_name, col_name in address_set.items():
                    if col_name in row.index:
                        value = row[col_name]
                        if pd.notna(value):
                            address_data[field_name] = str(value).strip()
                
                # Skip if no address data
                if not address_data.get('address1') and not address_data.get('city'):
                    df.at[idx, f'{set_prefix}osm_error'] = 'No address data'
                    addresses_failed += 1
                    continue
                
                # Filter by country if specified
                if country_filter:
                    row_country = address_data.get('country', '').upper()
                    if row_country and country_filter.upper() not in row_country:
                        df.at[idx, f'{set_prefix}osm_error'] = f'Filtered: country {row_country} != {country_filter}'
                        continue
                
                # Validate address
                result = validator.validate(address_data, country_filter)
                
                api_calls += 1
                if result.get('from_cache'):
                    cache_hits += 1
                else:
                    cache_misses += 1
                
                api_time = result.get('api_time_ms', 0)
                api_times.append(api_time)
                
                # Update DataFrame
                if result.get('success'):
                    validated_addr = result.get('validated_address', {})
                    df.at[idx, f'{set_prefix}osm_validated'] = True
                    df.at[idx, f'{set_prefix}osm_lat'] = validated_addr.get('latitude')
                    df.at[idx, f'{set_prefix}osm_lon'] = validated_addr.get('longitude')
                    df.at[idx, f'{set_prefix}osm_confidence'] = result.get('confidence_score', 0)
                    df.at[idx, f'{set_prefix}osm_match_type'] = result.get('match_type')
                    df.at[idx, f'{set_prefix}osm_display_name'] = result.get('metadata', {}).get('osm_display_name')
                    
                    addresses_validated += 1
                    confidences.append(result.get('confidence_score', 0))
                else:
                    df.at[idx, f'{set_prefix}osm_error'] = result.get('error')
                    df.at[idx, f'{set_prefix}osm_match_type'] = result.get('match_type', 'none')
                    
                    if result.get('metadata', {}).get('is_po_box'):
                        df.at[idx, f'{set_prefix}osm_is_po_box'] = True
                        po_box_count += 1
                    
                    addresses_failed += 1
                
                validation_results.append(result)
                
                # Track per-address timing
                row_duration = (time.time() - row_start) * 1000
                per_address_timing.append({
                    'row_index': int(idx),
                    'address_set': set_idx,
                    'duration_ms': round(row_duration, 2),
                    'api_time_ms': api_time,
                    'success': result.get('success', False),
                    'confidence': result.get('confidence_score', 0),
                    'is_po_box': result.get('metadata', {}).get('is_po_box', False),
                })
                
                # Update progress periodically
                if (idx + 1) % 10 == 0 or idx == total_addresses - 1:
                    progress = 15 + int((idx + 1) / total_addresses * 70)
                    self.update_state(
                        state='PROGRESS',
                        meta={
                            'progress': progress,
                            'stage': 'validating',
                            'addresses_processed': idx + 1,
                            'total_addresses': total_addresses,
                            'current_set': set_idx + 1,
                            'total_sets': len(address_sets),
                        }
                    )
        
        validation_time = time.time() - validation_start
        logger.info(f"Validation complete in {validation_time:.2f}s")
        
        self.update_state(state='PROGRESS', meta={'progress': 85, 'stage': 'validation_complete'})
        
        # ================================================================
        # 6. Calculate statistics
        # ================================================================
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        median_confidence = statistics.median(confidences) if confidences else 0
        
        avg_api_time = sum(api_times) / len(api_times) if api_times else 0
        sorted_times = sorted(api_times)
        p95_idx = int(len(sorted_times) * 0.95)
        p99_idx = int(len(sorted_times) * 0.99)
        p95_api_time = sorted_times[p95_idx] if sorted_times and p95_idx < len(sorted_times) else 0
        p99_api_time = sorted_times[p99_idx] if sorted_times and p99_idx < len(sorted_times) else 0
        
        cache_hit_rate = (cache_hits / api_calls * 100) if api_calls > 0 else 0
        
        # Count match types
        exact_matches = sum(1 for r in validation_results if r.get('match_type') == 'exact')
        partial_matches = sum(1 for r in validation_results if r.get('match_type') == 'partial')
        no_matches = sum(1 for r in validation_results if r.get('match_type') == 'none')
        
        # ================================================================
        # 7. Save enriched file to MinIO
        # ================================================================
        save_start = time.time()
        
        original_filename = source_path.split('/')[-1]
        base_name = original_filename.rsplit('.', 1)[0]
        enriched_filename = f"{base_name}_osm_enriched.xlsx"
        enriched_path = f"enriched/{file_id}/{enriched_filename}"
        
        output_buffer = BytesIO()
        df.to_excel(output_buffer, index=False, engine='openpyxl')
        output_buffer.seek(0)
        
        minio_service.client.put_object(
            minio_service.bucket_name,
            enriched_path,
            output_buffer,
            length=output_buffer.getbuffer().nbytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        
        save_time = time.time() - save_start
        logger.info(f"Saved enriched file to MinIO: {enriched_path}")
        
        self.update_state(state='PROGRESS', meta={'progress': 95, 'stage': 'file_saved'})
        
        # ================================================================
        # 8. Build final results
        # ================================================================
        total_duration = time.time() - start_time
        
        slowest_addresses = sorted(
            per_address_timing,
            key=lambda x: x['duration_ms'],
            reverse=True
        )[:10]
        
        final_results = {
            'execution_id': execution_id,
            'file_id': file_id,
            'status': 'completed',
            'started_at': results_data['started_at'],
            'completed_at': datetime.utcnow().isoformat(),
            
            # Configuration
            'country_filter': country_filter,
            'source_file_stage': source_file_stage,
            'enable_caching': enable_caching,
            
            # Counts
            'total_rows': len(df),
            'address_sets_detected': len(address_sets),
            'addresses_processed': addresses_validated + addresses_failed,
            'addresses_validated': addresses_validated,
            'addresses_failed': addresses_failed,
            'po_boxes_detected': po_box_count,
            
            # Confidence metrics
            'average_confidence': round(avg_confidence, 2),
            'median_confidence': round(median_confidence, 2),
            'confidence_distribution': {
                'high': sum(1 for c in confidences if c >= 80),
                'medium': sum(1 for c in confidences if 50 <= c < 80),
                'low': sum(1 for c in confidences if c < 50),
            },
            
            # Match type breakdown
            'match_types': {
                'exact': exact_matches,
                'partial': partial_matches,
                'none': no_matches,
                'po_box': po_box_count,
            },
            
            # API performance
            'api_calls_total': api_calls,
            'cache_hits': cache_hits,
            'cache_misses': cache_misses,
            'cache_hit_rate': round(cache_hit_rate, 2),
            'api_average_response_time_ms': round(avg_api_time, 2),
            'api_p95_response_time_ms': p95_api_time,
            'api_p99_response_time_ms': p99_api_time,
            
            # Timing breakdown
            'total_duration_seconds': round(total_duration, 2),
            'timing_breakdown': {
                'load_seconds': round(load_time, 2),
                'detection_seconds': round(detection_time, 2),
                'validation_seconds': round(validation_time, 2),
                'save_seconds': round(save_time, 2),
            },
            
            # Output paths
            'enriched_file_path': enriched_path,
            'results_path': f"{OSM_RESULTS_PREFIX}/{execution_id}/results.json",
            
            # Detected columns
            'detected_address_sets': address_sets,
            
            # Detailed timing
            'slowest_addresses': slowest_addresses,
            'per_address_timing_sample': per_address_timing[:100],
        }
        
        # ================================================================
        # 9. Save results to MinIO
        # ================================================================
        _save_results_to_minio(minio_service, execution_id, final_results)
        
        logger.info(
            f"✅ OSM validation completed successfully",
            extra={'extra_fields': {
                'execution_id': execution_id,
                'file_id': file_id,
                'duration_seconds': total_duration,
                'addresses_validated': addresses_validated,
                'average_confidence': avg_confidence,
                'po_boxes_detected': po_box_count
            }}
        )

        self.update_state(state='SUCCESS', meta={'progress': 100, 'stage': 'complete'})

        # Fire notification (needs a short-lived DB session)
        try:
            from src.core.database import db_config
            from services.notification_helpers import notify_task_completed
            db = next(db_config.get_platform_session())
            try:
                notify_task_completed(
                    db,
                    task_type="osm_validation",
                    task_id=execution_id,
                    result_summary=(
                        f"{addresses_validated} addresses validated, "
                        f"avg confidence {avg_confidence:.0f}%, "
                        f"{po_box_count} PO boxes detected"
                    ),
                    user_id="CELERY_WORKER",
                    file_id=file_id,
                )
            finally:
                db.close()
        except Exception:
            pass  # Notification must never break the task

        return final_results
        
    except Exception as e:
        error_message = str(e)
        error_type = type(e).__name__
        
        logger.error(
            f"❌ OSM validation task failed: {error_message}",
            extra={'extra_fields': {
                'execution_id': execution_id,
                'file_id': file_id,
                'error_type': error_type
            }},
            exc_info=True
        )
        
        # Save error to MinIO
        error_results = {
            'execution_id': execution_id,
            'file_id': file_id,
            'status': 'failed',
            'started_at': results_data.get('started_at'),
            'completed_at': datetime.utcnow().isoformat(),
            'error': error_message,
            'error_type': error_type,
        }
        
        try:
            if minio_service is None:
                minio_service = _get_minio_client()
            _save_results_to_minio(minio_service, execution_id, error_results)
        except Exception as save_error:
            logger.error(f"Failed to save error results to MinIO: {save_error}")

        # Fire failure notification
        try:
            from src.core.database import db_config
            from services.notification_helpers import notify_task_failed
            db = next(db_config.get_platform_session())
            try:
                notify_task_failed(
                    db,
                    task_type="osm_validation",
                    task_id=execution_id,
                    error_message=error_message,
                    user_id="CELERY_WORKER",
                    file_id=file_id,
                )
            finally:
                db.close()
        except Exception:
            pass  # Notification must never break the task

        raise


# ============================================================================
# HELPER FUNCTION - Get results from MinIO
# ============================================================================

def get_osm_validation_results(execution_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve OSM validation results from MinIO.
    
    Args:
        execution_id: The Celery task ID
        
    Returns:
        Results dict or None if not found
    """
    try:
        minio_service = _get_minio_client()
        
        # Results stored in: dataforge-files/osm-results/{execution_id}/results.json
        object_path = f"{OSM_RESULTS_PREFIX}/{execution_id}/results.json"
        response = minio_service.client.get_object(minio_service.bucket_name, object_path)
        data = json.loads(response.read().decode('utf-8'))
        response.close()
        response.release_conn()
        
        return data
        
    except Exception as e:
        logger.warning(f"Could not retrieve results for {execution_id}: {e}")
        return None


__all__ = ['osm_validate_task', 'OSMNominatimValidator', 'AddressColumnDetector', 'get_osm_validation_results']
