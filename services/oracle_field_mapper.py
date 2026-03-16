"""
Oracle Field Mapper
Maps CSV columns to Oracle JSON payload structure
Handles nested objects, arrays, and complex transformations
"""
from typing import Dict, Any, List, Optional
import re
import logging
from copy import deepcopy

from src.models.oracle_models import OraclePayloadTemplate

logger = logging.getLogger(__name__)


class OracleFieldMapper:
    """Maps CSV data to Oracle JSON payload structure"""
    
    def __init__(self, template: OraclePayloadTemplate):
        """
        Initialize field mapper
        
        Args:
            template: OraclePayloadTemplate instance
        """
        self.template = template
        self.payload_template = template.payload_template
        self.field_mappings = template.field_mappings
        self.default_values = template.default_values or {}
    
    # ========================================================================
    # Main Mapping Method
    # ========================================================================
    
    def map_data_to_payload(self, csv_row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map CSV row data to Oracle JSON payload
        
        Args:
            csv_row: Dictionary of CSV column -> value
            
        Returns:
            Oracle JSON payload
        """
        # Start with a deep copy of the template
        payload = deepcopy(self.payload_template)
        
        # Replace placeholders with actual values
        payload = self._replace_placeholders(payload, csv_row)
        
        # Apply default values for missing fields
        payload = self._apply_defaults(payload)
        
        # Clean up any remaining placeholders
        payload = self._remove_empty_placeholders(payload)
        
        return payload
    
    # ========================================================================
    # Placeholder Replacement
    # ========================================================================
    
    def _replace_placeholders(
        self,
        obj: Any,
        csv_row: Dict[str, Any]
    ) -> Any:
        """
        Recursively replace placeholders in payload template
        
        Args:
            obj: Template object (dict, list, or primitive)
            csv_row: CSV row data
            
        Returns:
            Object with placeholders replaced
        """
        if isinstance(obj, dict):
            result = {}
            for key, value in obj.items():
                result[key] = self._replace_placeholders(value, csv_row)
            return result
        
        elif isinstance(obj, list):
            return [self._replace_placeholders(item, csv_row) for item in obj]
        
        elif isinstance(obj, str):
            # Check if this is a placeholder
            return self._replace_placeholder_string(obj, csv_row)
        
        else:
            # Primitive value (number, boolean, null)
            return obj
    
    def _replace_placeholder_string(
        self,
        text: str,
        csv_row: Dict[str, Any]
    ) -> Any:
        """
        Replace placeholder in a string
        
        Args:
            text: String potentially containing ${variable} placeholders
            csv_row: CSV row data
            
        Returns:
            Replaced value (could be string, number, boolean, or None)
        """
        # Pattern: ${variable_name}
        pattern = r'\$\{([a-zA-Z0-9_]+)\}'
        
        # Check if entire string is a single placeholder
        match = re.fullmatch(pattern, text)
        if match:
            variable_name = match.group(1)
            return self._get_csv_value(variable_name, csv_row)
        
        # Check if string contains multiple placeholders
        if '${' in text:
            # Replace all placeholders in the string
            def replacer(match):
                variable_name = match.group(1)
                value = self._get_csv_value(variable_name, csv_row)
                return str(value) if value is not None else ''
            
            return re.sub(pattern, replacer, text)
        
        # No placeholders, return as-is
        return text
    
    def _get_csv_value(
        self,
        variable_name: str,
        csv_row: Dict[str, Any]
    ) -> Any:
        """
        Get value from CSV row for a variable
        
        Args:
            variable_name: Variable name from placeholder
            csv_row: CSV row data
            
        Returns:
            Value from CSV or None
        """
        # Variable name should match a key in field_mappings
        # The field_mappings maps csv_column -> oracle_path
        # But for placeholders, we need csv_column -> value
        
        # Check if variable_name exists in CSV row
        if variable_name in csv_row:
            value = csv_row[variable_name]
            
            # Convert data types if needed
            return self._convert_value(value, variable_name)
        
        # Check field_mappings in reverse (oracle_path -> csv_column)
        for csv_column, oracle_path in self.field_mappings.items():
            if variable_name == csv_column:
                if csv_column in csv_row:
                    value = csv_row[csv_column]
                    return self._convert_value(value, csv_column)
        
        logger.warning(f"Variable '{variable_name}' not found in CSV row")
        return None
    
    # ========================================================================
    # Value Conversion
    # ========================================================================
    
    def _convert_value(self, value: Any, field_name: str) -> Any:
        """
        Convert value to appropriate data type
        
        Args:
            value: Raw value
            field_name: Field name for type lookup
            
        Returns:
            Converted value
        """
        # Handle None/empty
        if value is None or value == '' or (isinstance(value, str) and value.strip() == ''):
            return None
        
        # Check if template specifies data type
        if self.template.field_data_types and field_name in self.template.field_data_types:
            expected_type = self.template.field_data_types[field_name].lower()
            
            try:
                if expected_type == 'boolean':
                    # Convert to boolean
                    if isinstance(value, bool):
                        return value
                    if isinstance(value, str):
                        return value.lower() in ['true', '1', 'yes', 'y']
                    return bool(value)
                
                elif expected_type == 'integer' or expected_type == 'int':
                    return int(value)
                
                elif expected_type == 'number' or expected_type == 'float':
                    return float(value)
                
                elif expected_type == 'string':
                    return str(value)
                
            except (ValueError, TypeError) as e:
                logger.warning(f"Failed to convert '{field_name}' to {expected_type}: {str(e)}")
                return value
        
        # Try to infer type from value
        if isinstance(value, str):
            # Try to convert string to appropriate type
            
            # Boolean
            if value.lower() in ['true', 'false']:
                return value.lower() == 'true'
            
            # Number
            try:
                if '.' in value:
                    return float(value)
                else:
                    return int(value)
            except ValueError:
                pass
        
        return value
    
    # ========================================================================
    # Default Values
    # ========================================================================
    
    def _apply_defaults(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply default values to payload
        
        Args:
            payload: Payload with placeholders replaced
            
        Returns:
            Payload with defaults applied
        """
        if not self.default_values:
            return payload
        
        for field_path, default_value in self.default_values.items():
            # Set default if field is None or missing
            current_value = self._get_nested_value(payload, field_path)
            
            if current_value is None:
                self._set_nested_value(payload, field_path, default_value)
        
        return payload
    
    # ========================================================================
    # Nested Path Operations
    # ========================================================================
    
    def _get_nested_value(self, obj: Dict[str, Any], path: str) -> Any:
        """
        Get value from nested dict using path
        
        Args:
            obj: Dictionary
            path: Dot-separated path (e.g., "SupplierSites[0].City")
            
        Returns:
            Value at path or None
        """
        parts = self._parse_path(path)
        
        current = obj
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list):
                try:
                    idx = int(part)
                    current = current[idx] if idx < len(current) else None
                except (ValueError, IndexError):
                    return None
            else:
                return None
            
            if current is None:
                return None
        
        return current
    
    def _set_nested_value(
        self,
        obj: Dict[str, Any],
        path: str,
        value: Any
    ) -> None:
        """
        Set value in nested dict using path
        
        Args:
            obj: Dictionary
            path: Dot-separated path
            value: Value to set
        """
        parts = self._parse_path(path)
        
        current = obj
        for i, part in enumerate(parts[:-1]):
            if isinstance(current, dict):
                if part not in current:
                    # Create intermediate structure
                    next_part = parts[i + 1]
                    if next_part.isdigit():
                        current[part] = []
                    else:
                        current[part] = {}
                current = current[part]
            elif isinstance(current, list):
                try:
                    idx = int(part)
                    # Extend list if needed
                    while len(current) <= idx:
                        current.append({})
                    current = current[idx]
                except ValueError:
                    return
        
        # Set final value
        final_key = parts[-1]
        if isinstance(current, dict):
            current[final_key] = value
        elif isinstance(current, list):
            try:
                idx = int(final_key)
                while len(current) <= idx:
                    current.append(None)
                current[idx] = value
            except ValueError:
                pass
    
    def _parse_path(self, path: str) -> List[str]:
        """
        Parse path into parts
        
        Args:
            path: Path like "SupplierSites[0].Address.City"
            
        Returns:
            List of parts: ["SupplierSites", "0", "Address", "City"]
        """
        # Split by . and [ and ]
        parts = re.split(r'\.|\[|\]', path)
        # Remove empty strings
        parts = [p for p in parts if p]
        return parts
    
    # ========================================================================
    # Cleanup
    # ========================================================================
    
    def _remove_empty_placeholders(self, obj: Any) -> Any:
        """
        Remove fields that still contain unreplaced placeholders
        
        Args:
            obj: Payload object
            
        Returns:
            Cleaned object
        """
        if isinstance(obj, dict):
            result = {}
            for key, value in obj.items():
                cleaned_value = self._remove_empty_placeholders(value)
                # Only include if not an empty placeholder
                if not self._is_empty_placeholder(cleaned_value):
                    result[key] = cleaned_value
            return result
        
        elif isinstance(obj, list):
            result = []
            for item in obj:
                cleaned_item = self._remove_empty_placeholders(item)
                if not self._is_empty_placeholder(cleaned_item):
                    result.append(cleaned_item)
            return result
        
        else:
            return obj
    
    def _is_empty_placeholder(self, value: Any) -> bool:
        """Check if value is an unreplaced placeholder"""
        if isinstance(value, str):
            # Check for ${variable} pattern
            return bool(re.match(r'^\$\{[a-zA-Z0-9_]+\}$', value))
        return False
    
    # ========================================================================
    # Validation
    # ========================================================================
    
    def validate_mapping(self, csv_row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that CSV row can be mapped successfully
        
        Args:
            csv_row: CSV row data
            
        Returns:
            Dict with validation results:
            {
                'valid': bool,
                'missing_fields': List[str],
                'warnings': List[str]
            }
        """
        missing_fields = []
        warnings = []
        
        # Check required fields
        for field in self.template.required_fields:
            if field not in csv_row or csv_row[field] is None or csv_row[field] == '':
                missing_fields.append(field)
        
        # Check for unmapped placeholders
        template_str = str(self.payload_template)
        placeholders = re.findall(r'\$\{([a-zA-Z0-9_]+)\}', template_str)
        
        for placeholder in set(placeholders):
            if placeholder not in csv_row and placeholder not in self.default_values:
                warnings.append(f"Placeholder '${{{placeholder}}}' may not be filled")
        
        return {
            'valid': len(missing_fields) == 0,
            'missing_fields': missing_fields,
            'warnings': warnings
        }
