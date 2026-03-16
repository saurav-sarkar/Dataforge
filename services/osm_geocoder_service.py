"""
OSM Geocoder Service
===================

Service for geocoding addresses using OpenStreetMap Nominatim API.
Integrates with existing Addr-backend OSM implementation.

NOTE: This service adapts the existing OSM validator from Addr-backend
located at: /home/claude/addr-backend/services/osm_validator.py

Author: DataForge AI
Date: 2026-01-12
"""

from typing import Dict, Optional, Tuple
import time
import requests
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class OSMGeocoderService:
    """
    OSM Geocoding Service
    
    Provides address geocoding and validation using OpenStreetMap Nominatim API.
    Implements rate limiting and retry logic.
    """
    
    def __init__(
        self,
        endpoint: str = "https://nominatim.openstreetmap.org/search",
        rate_limit_per_sec: float = 1.0,
        timeout_seconds: int = 10,
        retry_attempts: int = 3
    ):
        self.endpoint = endpoint
        self.rate_limit_per_sec = rate_limit_per_sec
        self.timeout_seconds = timeout_seconds
        self.retry_attempts = retry_attempts
        self.last_request_time = 0
        
    def geocode_address(
        self,
        address1: str,
        city: str,
        state: Optional[str] = None,
        postal_code: Optional[str] = None,
        country: str = "US"
    ) -> Dict:
        """
        Geocode an address using OSM Nominatim
        
        Args:
            address1: Street address
            city: City name
            state: State/province code
            postal_code: Postal/ZIP code
            country: Country code (ISO 3166-1 alpha-2)
            
        Returns:
            Dictionary with geocoding results:
            {
                "success": bool,
                "latitude": float,
                "longitude": float,
                "osm_place_id": str,
                "osm_type": str,
                "confidence": float,
                "formatted_address": str,
                "message": str
            }
        """
        # Build full address
        address_parts = [address1, city]
        if state:
            address_parts.append(state)
        if postal_code:
            address_parts.append(postal_code)
        if country:
            address_parts.append(country)
        
        full_address = ", ".join(address_parts)
        
        logger.info(f"Geocoding address: {full_address}")
        
        try:
            # Apply rate limiting
            self._apply_rate_limit()
            
            # Build request parameters
            params = {
                "q": full_address,
                "format": "json",
                "addressdetails": 1,
                "limit": 1
            }
            
            # Make request with retries
            for attempt in range(self.retry_attempts):
                try:
                    response = requests.get(
                        self.endpoint,
                        params=params,
                        timeout=self.timeout_seconds,
                        headers={"User-Agent": "DataForge-AI/1.0"}
                    )
                    
                    if response.status_code == 200:
                        results = response.json()
                        
                        if results and len(results) > 0:
                            result = results[0]
                            
                            return {
                                "success": True,
                                "latitude": float(result.get("lat")),
                                "longitude": float(result.get("lon")),
                                "osm_place_id": result.get("place_id"),
                                "osm_type": result.get("type"),
                                "confidence": self._calculate_confidence(result),
                                "formatted_address": result.get("display_name"),
                                "message": "Geocoding successful"
                            }
                        else:
                            return {
                                "success": False,
                                "message": "No results found for address"
                            }
                    
                    elif response.status_code == 429:
                        # Rate limited, wait and retry
                        wait_time = 2 ** attempt  # Exponential backoff
                        logger.warning(f"Rate limited, waiting {wait_time}s before retry {attempt + 1}")
                        time.sleep(wait_time)
                        continue
                    
                    else:
                        return {
                            "success": False,
                            "message": f"API error: {response.status_code}"
                        }
                
                except requests.exceptions.Timeout:
                    logger.warning(f"Request timeout on attempt {attempt + 1}")
                    if attempt == self.retry_attempts - 1:
                        return {
                            "success": False,
                            "message": "Request timeout after retries"
                        }
                    time.sleep(1)
                
                except requests.exceptions.RequestException as e:
                    logger.error(f"Request error: {e}")
                    return {
                        "success": False,
                        "message": f"Request error: {str(e)}"
                    }
            
            return {
                "success": False,
                "message": "Max retries exceeded"
            }
        
        except Exception as e:
            logger.error(f"Geocoding error: {e}", exc_info=True)
            return {
                "success": False,
                "message": f"Error: {str(e)}"
            }
    
    def _apply_rate_limit(self):
        """Apply rate limiting between requests"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 1.0 / self.rate_limit_per_sec
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _calculate_confidence(self, result: Dict) -> float:
        """
        Calculate confidence score based on OSM result
        
        Returns:
            Confidence score (0-100)
        """
        confidence = 50.0  # Base confidence
        
        # Increase confidence for exact matches
        if result.get("class") == "building":
            confidence += 20
        
        if result.get("type") in ["house", "residential"]:
            confidence += 10
        
        # Address details present
        if result.get("address"):
            address = result["address"]
            if address.get("house_number"):
                confidence += 10
            if address.get("road"):
                confidence += 10
        
        return min(100.0, confidence)
    
    def validate_po_box(self, address1: str) -> bool:
        """
        Check if address is a PO Box
        
        Args:
            address1: Street address
            
        Returns:
            True if PO Box detected
        """
        import re
        
        address_upper = address1.upper()
        po_box_patterns = [
            r'\bP\.?O\.?\s*BOX\b',
            r'\bPOST\s*OFFICE\s*BOX\b',
            r'\bPO\s*BOX\b',
        ]
        
        return any(re.search(pattern, address_upper) for pattern in po_box_patterns)


# TODO: Integrate with existing Addr-backend OSM validator
# Location: /home/claude/addr-backend/services/osm_validator.py
#
# The existing implementation has:
# - More sophisticated geocoding logic
# - USPS integration for US addresses
# - Better error handling
# - Caching mechanism
#
# Next steps:
# 1. Review addr-backend/services/osm_validator.py
# 2. Extract common functionality
# 3. Create unified service that works for both systems
# 4. Add caching layer (Redis)
# 5. Add batch geocoding support
