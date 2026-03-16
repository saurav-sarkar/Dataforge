"""
DataForge AI - Column Detection Engine (CORRECTED & ENHANCED)
Intelligently detects and maps address columns in uploaded files

KEY CORRECTIONS:
1. Added COUNTRY field support throughout
2. Supports N number of address sets (unlimited)
3. Unique row identification with row_uuid
4. Preserves ALL rows including duplicates
5. Flags bad/incomplete data but doesn't filter

Location: services/column_detection_service.py
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import re
import uuid
from fuzzywuzzy import fuzz
from sqlalchemy.orm import Session
from src.core.logging import get_logger

logger = get_logger(__name__)


class ColumnDetectionEngine:
    """
    Detects and maps address columns from uploaded files.
    
    CRITICAL FEATURES:
    - Supports N number of address sets (unlimited)
    - Unique row identification (row_uuid)
    - Preserves ALL rows (duplicates, bad data, incomplete)
    - Country field support
    - Fuzzy matching for column names
    - Confidence scoring
    """
    
    # Address field patterns (UPDATED: Added country)
    ADDRESS_PATTERNS = {
        'entity_name': [
            'name', 'vendor', 'supplier', 'customer', 'company', 
            'business', 'organization', 'entity', 'merchant', 'party'
        ],
        'address_line_1': [
            'address1', 'address 1', 'addr1', 'street', 
            'street address', 'address line 1', 'line1', 'address',
            'addr', 'street1'
        ],
        'address_line_2': [
            'address2', 'address 2', 'addr2', 'suite', 
            'apt', 'unit', 'address line 2', 'line2', 'building',
            'floor', 'room'
        ],
        'address_line_3': [
            'address3', 'address 3', 'addr3', 'address line 3', 
            'line3', 'landmark', 'location'
        ],
        'city': [
            'city', 'town', 'municipality', 'locality', 'place'
        ],
        'state': [
            'state', 'province', 'region', 'st', 'county', 
            'state/province', 'territory'
        ],
        'postal_code': [
            'zip', 'postal', 'postcode', 'zipcode', 
            'zip code', 'postal code', 'post code', 'pincode', 'pin'
        ],
        'country': [
            'country', 'nation', 'country code', 'country name',
            'ctry', 'cntry', 'iso country'
        ],
    }
    
    # Address set prefixes (UNLIMITED - will detect ALL)
    # This is NOT exhaustive - system will detect ANY prefix pattern
    ADDRESS_SET_PREFIXES = [
        # Shipping
        'ship to', 'ship-to', 'shipto', 'shipping', 'delivery',
        # Billing
        'bill to', 'bill-to', 'billto', 'billing', 'invoice',
        # Home/Permanent
        'home', 'permanent', 'primary', 'main', 'principal',
        # Work/Business
        'work', 'office', 'business', 'corporate',
        # Mailing
        'mailing', 'postal', 'correspondence',
        # Remittance
        'remit to', 'remit-to', 'remitto', 'remittance', 'payment',
        # Location/Site
        'location', 'site', 'facility', 'plant', 'warehouse',
        # Contact
        'contact', 'alternate', 'emergency', 'other',
        # Customer-specific
        'sold to', 'sold-to', 'customer', 'buyer',
        # Supplier-specific
        'supplier', 'vendor', 'manufacturer', 'origin',
        # Generic numbered
        'address1', 'address2', 'address3', 'addr1', 'addr2', 'addr3',
        # Any other prefix will be detected automatically
    ]
    
    def __init__(self, db: Session = None):
        """
        Initialize column detection engine.
        
        Args:
            db: Optional database session for saving mappings
        """
        self.db = db
        logger.info("ColumnDetectionEngine initialized with unlimited address set support")
    
    def add_row_identifiers(
        self, 
        df: pd.DataFrame,
        file_id: str = None,
        preserve_original_index: bool = True
    ) -> pd.DataFrame:
        """
        Add unique identifiers to every row.
        
        CRITICAL: This ensures every row can be tracked throughout the entire workflow.
        
        Args:
            df: Input DataFrame
            file_id: Optional file UUID for correlation
            preserve_original_index: Keep original DataFrame index
            
        Returns:
            DataFrame with added columns:
            - row_uuid: Unique identifier for this row (UUID)
            - row_sequence: Sequential row number (1-indexed)
            - file_id: File UUID (if provided)
            - original_index: Original DataFrame index (if preserve_original_index=True)
        """
        df_identified = df.copy()
        
        # Add unique row UUID (permanent identifier)
        df_identified.insert(0, 'row_uuid', [str(uuid.uuid4()) for _ in range(len(df))])
        
        # Add sequential row number (1-indexed for Excel compatibility)
        df_identified.insert(1, 'row_sequence', range(1, len(df) + 1))
        
        # Add file ID if provided
        if file_id:
            df_identified.insert(2, 'file_id', file_id)
        
        # Preserve original index if requested
        if preserve_original_index:
            df_identified.insert(3, 'original_index', df.index)
        
        logger.info(
            f"✅ Added row identifiers: {len(df)} rows, each with unique row_uuid",
            extra={'extra_fields': {
                'total_rows': len(df),
                'file_id': file_id,
                'has_original_index': preserve_original_index
            }}
        )
        
        return df_identified
    
    def detect_columns(
        self, 
        df: pd.DataFrame,
        confidence_threshold: float = 0.6,
        require_minimum_fields: bool = True,
        detect_all_sets: bool = True
    ) -> List[Dict]:
        """
        Detect ALL address column sets in the DataFrame.
        
        CRITICAL: This detects N number of address sets (unlimited).
        
        Args:
            df: Input DataFrame
            confidence_threshold: Minimum confidence to propose mapping (0-1)
            require_minimum_fields: Require at least address + city
            detect_all_sets: Detect all possible sets (unlimited)
            
        Returns:
            List of ALL detected address sets with mappings
            
        Example return for file with 3 address sets:
        [
            {
                'address_set_name': 'Ship To',
                'address_set_id': 'set_1',
                'column_mappings': {
                    'entity_name': 'Vendor Name',
                    'address_line_1': 'Ship To Address 1',
                    'city': 'Ship To City',
                    'state': 'Ship To State',
                    'postal_code': 'Ship To ZIP',
                    'country': 'Ship To Country'  # ← ADDED
                },
                'detection_confidence': 0.92,
                'field_confidences': {...},
                'sample_data': {...},
                'data_quality': {...}
            },
            {
                'address_set_name': 'Bill To',
                'address_set_id': 'set_2',
                ...
            },
            {
                'address_set_name': 'Home',
                'address_set_id': 'set_3',
                ...
            }
        ]
        """
        logger.info(
            f"🔍 Detecting ALL address sets in DataFrame: {len(df.columns)} columns, {len(df)} rows",
            extra={'extra_fields': {
                'total_columns': len(df.columns),
                'total_rows': len(df),
                'columns': list(df.columns)
            }}
        )
        
        columns = df.columns.tolist()
        detected_sets = []
        
        # Step 1: Group columns by address set prefix (UNLIMITED)
        address_sets = self._group_by_address_set_unlimited(columns)
        
        logger.info(
            f"📊 Grouped into {len(address_sets)} potential address sets: {list(address_sets.keys())}",
            extra={'extra_fields': {
                'total_sets': len(address_sets),
                'set_names': list(address_sets.keys())
            }}
        )
        
        # Step 2: Detect mappings for EACH address set
        set_counter = 1
        for set_name, set_columns in address_sets.items():
            mappings = {}
            confidences = {}
            
            # Try to map all fields (including country)
            for field_name, patterns in self.ADDRESS_PATTERNS.items():
                match = self._find_best_match(
                    set_columns, 
                    patterns, 
                    set_name
                )
                
                if match and match['confidence'] >= confidence_threshold:
                    mappings[field_name] = match['column']
                    confidences[field_name] = match['confidence']
            
            # Check if minimum fields are met
            has_minimum = (
                'address_line_1' in mappings and 
                'city' in mappings
            )
            
            # Include set if it meets minimum requirements (or if not required)
            if not require_minimum_fields or has_minimum:
                set_name_display = set_name if set_name else f'Address Set {set_counter}'
                set_id = f"set_{set_counter}"
                
                # Get sample data for preview
                sample_data = self._get_sample_data(df, mappings)
                
                # Analyze data quality for this address set
                data_quality = self._analyze_data_quality(df, mappings)
                
                detected_set = {
                    'address_set_name': set_name_display,
                    'address_set_id': set_id,
                    'address_set_priority': set_counter,
                    'column_mappings': mappings,
                    'detection_confidence': sum(confidences.values()) / len(confidences) if confidences else 0.0,
                    'detection_method': 'pattern',
                    'available_columns': set_columns,
                    'field_confidences': confidences,
                    'sample_data': sample_data,
                    'data_quality': data_quality,
                    'record_count': len(df),
                    'has_country_field': 'country' in mappings,  # Flag country presence
                }
                
                detected_sets.append(detected_set)
                
                logger.info(
                    f"✅ Detected address set #{set_counter} '{set_name_display}': "
                    f"{len(mappings)} fields mapped "
                    f"(confidence: {detected_set['detection_confidence']:.2f}, "
                    f"country: {'YES' if detected_set['has_country_field'] else 'NO'})",
                    extra={'extra_fields': {
                        'set_id': set_id,
                        'address_set': set_name_display,
                        'mappings': mappings,
                        'confidence': detected_set['detection_confidence'],
                        'has_country': detected_set['has_country_field']
                    }}
                )
                
                set_counter += 1
        
        # If no sets detected with prefixes, try global detection
        if not detected_sets:
            logger.warning("No address sets detected with prefixes, trying global detection")
            global_mapping = self._detect_global_mapping(df, columns, confidence_threshold)
            if global_mapping:
                detected_sets.append(global_mapping)
                logger.info(
                    f"✅ Detected global address set: "
                    f"{len(global_mapping['column_mappings'])} fields"
                )
        
        logger.info(
            f"🎯 Detection complete: {len(detected_sets)} address sets detected",
            extra={'extra_fields': {
                'total_sets': len(detected_sets),
                'sets': [s['address_set_name'] for s in detected_sets],
                'total_rows': len(df)
            }}
        )
        
        return detected_sets
    
    def _group_by_address_set_unlimited(
        self, 
        columns: List[str]
    ) -> Dict[Optional[str], List[str]]:
        """
        Group columns by address set prefix - UNLIMITED DETECTION.
        
        CRITICAL: This detects ANY number of address sets, not just known prefixes.
        
        Algorithm:
        1. Check known prefixes first
        2. Detect unknown prefixes by pattern analysis
        3. Group remaining columns as default set
        
        Returns:
            {'Ship To': [...], 'Bill To': [...], 'Set3': [...], None: [...]}
        """
        groups = {}
        ungrouped = []
        
        # Step 1: Group by known prefixes
        for col in columns:
            col_lower = col.lower().strip()
            
            found_prefix = None
            for prefix in self.ADDRESS_SET_PREFIXES:
                if col_lower.startswith(prefix):
                    found_prefix = self._normalize_prefix(prefix)
                    break
            
            if found_prefix:
                if found_prefix not in groups:
                    groups[found_prefix] = []
                groups[found_prefix].append(col)
            else:
                ungrouped.append(col)
        
        # Step 2: Detect unknown prefixes in ungrouped columns
        if ungrouped:
            unknown_sets = self._detect_unknown_prefixes(ungrouped)
            groups.update(unknown_sets)
            
            # Add remaining columns to default group
            remaining = [c for c in ungrouped if not any(c in v for v in unknown_sets.values())]
            if remaining:
                groups[None] = remaining
        
        return groups
    
    def _detect_unknown_prefixes(
        self, 
        columns: List[str]
    ) -> Dict[str, List[str]]:
        """
        Detect unknown address set prefixes by pattern analysis.
        
        Example:
        - "CustomAddr1_Street", "CustomAddr1_City" → Detected as "CustomAddr1" set
        - "Location_A_Address", "Location_A_City" → Detected as "Location A" set
        """
        groups = {}
        
        # Extract potential prefixes (text before address field keywords)
        address_keywords = ['address', 'addr', 'street', 'city', 'state', 'zip', 'postal', 'country']
        
        prefix_groups = {}
        for col in columns:
            col_lower = col.lower()
            
            # Find if column contains address keyword
            for keyword in address_keywords:
                if keyword in col_lower:
                    # Extract prefix (everything before the keyword)
                    parts = re.split(r'[_\s-]+', col_lower)
                    
                    # Find keyword position
                    keyword_idx = -1
                    for i, part in enumerate(parts):
                        if keyword in part:
                            keyword_idx = i
                            break
                    
                    if keyword_idx > 0:
                        # Prefix is everything before keyword
                        prefix = ' '.join(parts[:keyword_idx])
                        prefix_normalized = self._normalize_prefix(prefix)
                        
                        if prefix_normalized not in prefix_groups:
                            prefix_groups[prefix_normalized] = []
                        prefix_groups[prefix_normalized].append(col)
                        break
        
        # Only keep prefixes with multiple columns (likely an address set)
        for prefix, cols in prefix_groups.items():
            if len(cols) >= 2:  # At least 2 columns = likely an address set
                groups[prefix] = cols
        
        return groups
    
    def _normalize_prefix(self, prefix: str) -> str:
        """
        Normalize address set prefix for display.
        
        Examples:
        - 'ship-to' → 'Ship To'
        - 'shipto' → 'Shipto'
        - 'location_a' → 'Location A'
        """
        normalized = prefix.replace('-', ' ').replace('_', ' ').strip()
        normalized = ' '.join(word.capitalize() for word in normalized.split())
        return normalized
    
    def _find_best_match(
        self, 
        columns: List[str], 
        patterns: List[str],
        set_prefix: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Find best matching column for given patterns using fuzzy matching.
        
        Args:
            columns: List of column names to search
            patterns: List of patterns to match against
            set_prefix: Optional address set prefix to remove before matching
            
        Returns:
            {'column': 'Ship To Address 1', 'confidence': 0.95, 'pattern_matched': 'address1'}
        """
        best_match = None
        best_score = 0
        
        for col in columns:
            col_lower = col.lower().strip()
            
            # Remove prefix if present (for better pattern matching)
            if set_prefix:
                col_lower = col_lower.replace(set_prefix.lower(), '').strip()
            
            # Remove common separators
            col_clean = re.sub(r'[_\s-]+', ' ', col_lower).strip()
            
            for pattern in patterns:
                # Fuzzy matching
                score = fuzz.ratio(col_clean, pattern) / 100.0
                
                # Bonus for exact substring match
                if pattern in col_clean:
                    score += 0.15
                
                # Bonus for exact match
                if col_clean == pattern:
                    score += 0.25
                
                # Bonus for word match (handles "Ship To Country" matching "country")
                words = col_clean.split()
                if pattern in words:
                    score += 0.20
                
                if score > best_score:
                    best_score = min(score, 1.0)
                    best_match = {
                        'column': col,
                        'confidence': best_score,
                        'pattern_matched': pattern
                    }
        
        return best_match
    
    def _detect_global_mapping(
        self, 
        df: pd.DataFrame,
        columns: List[str],
        confidence_threshold: float
    ) -> Optional[Dict]:
        """
        Detect mapping when no address set prefixes found.
        (Fallback for simple files with single address set)
        """
        mappings = {}
        confidences = {}
        
        for field_name, patterns in self.ADDRESS_PATTERNS.items():
            match = self._find_best_match(columns, patterns)
            
            if match and match['confidence'] >= confidence_threshold:
                mappings[field_name] = match['column']
                confidences[field_name] = match['confidence']
        
        # Require at least address + city
        if 'address_line_1' in mappings and 'city' in mappings:
            sample_data = self._get_sample_data(df, mappings)
            data_quality = self._analyze_data_quality(df, mappings)
            
            return {
                'address_set_name': 'Default',
                'address_set_id': 'set_1',
                'address_set_priority': 1,
                'column_mappings': mappings,
                'detection_confidence': sum(confidences.values()) / len(confidences) if confidences else 0.0,
                'detection_method': 'pattern',
                'available_columns': columns,
                'field_confidences': confidences,
                'sample_data': sample_data,
                'data_quality': data_quality,
                'record_count': len(df),
                'has_country_field': 'country' in mappings,
            }
        
        return None
    
    def _get_sample_data(
        self, 
        df: pd.DataFrame, 
        mappings: Dict[str, str],
        sample_size: int = 3
    ) -> Dict[str, List]:
        """
        Get sample data from mapped columns for preview.
        
        CRITICAL: Samples from ALL rows, including bad/incomplete data.
        
        Returns:
            {'entity_name': ['ABC Corp', '', 'XYZ Inc'], ...}
        """
        sample_data = {}
        
        for field, col in mappings.items():
            if col in df.columns:
                # Get first N values (including NaN/empty)
                values = df[col].head(sample_size).tolist()
                # Convert to strings, preserve NaN as empty string
                sample_data[field] = [str(v) if pd.notna(v) else '' for v in values]
        
        return sample_data
    
    def _analyze_data_quality(
        self, 
        df: pd.DataFrame, 
        mappings: Dict[str, str]
    ) -> Dict:
        """
        Analyze data quality for mapped columns.
        
        CRITICAL: 
        - Reports on bad/incomplete data
        - Does NOT filter or exclude rows
        - Maintains all row counts
        
        Returns:
            {
                'total_rows': 1000,
                'complete_rows': 950,  # All required fields present
                'partial_rows': 30,    # Some fields missing
                'empty_rows': 20,      # All fields empty
                'field_completeness': {
                    'address_line_1': {'filled': 980, 'empty': 20, 'pct': 98.0},
                    'country': {'filled': 1000, 'empty': 0, 'pct': 100.0}
                },
                'has_duplicates': True,
                'duplicate_count': 15,
                'quality_score': 92.5
            }
        """
        total_rows = len(df)
        
        # Check completeness for each field
        field_stats = {}
        for field, col in mappings.items():
            if col in df.columns:
                filled = df[col].notna().sum()
                empty = total_rows - filled
                pct = (filled / total_rows * 100) if total_rows > 0 else 0
                
                field_stats[field] = {
                    'filled': int(filled),
                    'empty': int(empty),
                    'percentage_filled': round(pct, 2)
                }
        
        # Count rows by completeness
        required_fields = ['address_line_1', 'city']
        if all(mappings.get(f) in df.columns for f in required_fields):
            required_cols = [mappings[f] for f in required_fields]
            
            # Complete rows: all required fields filled
            complete_mask = df[required_cols].notna().all(axis=1)
            complete_rows = complete_mask.sum()
            
            # Empty rows: all required fields empty
            empty_mask = df[required_cols].isna().all(axis=1)
            empty_rows = empty_mask.sum()
            
            # Partial rows: some but not all required fields filled
            partial_rows = total_rows - complete_rows - empty_rows
        else:
            complete_rows = 0
            partial_rows = 0
            empty_rows = total_rows
        
        # Check for duplicates (but preserve them!)
        mapped_cols = [mappings[f] for f in mappings if mappings[f] in df.columns]
        if mapped_cols:
            duplicates = df[mapped_cols].duplicated(keep=False)
            has_duplicates = duplicates.any()
            duplicate_count = duplicates.sum()
        else:
            has_duplicates = False
            duplicate_count = 0
        
        # Calculate overall quality score
        quality_score = (complete_rows / total_rows * 100) if total_rows > 0 else 0
        
        return {
            'total_rows': total_rows,
            'complete_rows': int(complete_rows),
            'partial_rows': int(partial_rows),
            'empty_rows': int(empty_rows),
            'field_completeness': field_stats,
            'has_duplicates': bool(has_duplicates),
            'duplicate_count': int(duplicate_count),
            'quality_score': round(quality_score, 2)
        }
    
    def validate_mapping(
        self, 
        df: pd.DataFrame, 
        mapping: Dict
    ) -> Dict:
        """
        Validate that a mapping is applicable to the DataFrame.
        
        CRITICAL: Validation flags issues but doesn't prevent processing.
        
        Args:
            df: Input DataFrame
            mapping: Proposed mapping to validate
            
        Returns:
            {
                'valid': True/False,
                'errors': [...],      # Critical issues
                'warnings': [...],    # Non-critical issues
                'statistics': {...},
                'can_process': True   # Always True unless columns missing
            }
        """
        errors = []
        warnings = []
        statistics = {}
        
        column_mappings = mapping.get('column_mappings', {})
        
        # CRITICAL: Check all mapped columns exist
        for field, col in column_mappings.items():
            if col not in df.columns:
                errors.append(f"Column '{col}' not found in file")
        
        # Check for required fields
        required = ['address_line_1', 'city']
        for field in required:
            if field not in column_mappings:
                warnings.append(f"Required field '{field}' not mapped")
        
        # Check for country field
        if 'country' not in column_mappings:
            warnings.append("Country field not detected - will default to system setting")
        
        # Check for data quality in mapped columns
        for field, col in column_mappings.items():
            if col in df.columns:
                null_count = df[col].isna().sum()
                null_pct = (null_count / len(df)) * 100 if len(df) > 0 else 0
                
                statistics[field] = {
                    'column': col,
                    'total_values': len(df),
                    'null_count': int(null_count),
                    'null_percentage': round(null_pct, 2),
                    'sample_values': df[col].dropna().head(3).tolist()
                }
                
                if null_pct > 50:
                    warnings.append(
                        f"Column '{col}' has {null_pct:.1f}% empty values - data quality may be poor"
                    )
                elif null_pct > 90:
                    warnings.append(
                        f"Column '{col}' has {null_pct:.1f}% empty values - most data is missing"
                    )
        
        # Can process if columns exist (even with warnings)
        can_process = len(errors) == 0
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'statistics': statistics,
            'can_process': can_process,
            'total_rows': len(df),
            'message': 'Ready to process' if can_process else 'Cannot process - columns missing'
        }


__all__ = ['ColumnDetectionEngine']
