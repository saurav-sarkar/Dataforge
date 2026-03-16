"""
Oracle HTTP Client
Wrapper for making HTTP requests to Oracle Fusion Cloud APIs
Includes retry logic, error handling, and request/response logging
"""
from typing import Dict, Any, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging
import time

from src.models.oracle_models import OracleAPIConfig
from services.oracle_auth_handler import OracleAuthHandler

logger = logging.getLogger(__name__)


class OracleHTTPClient:
    """HTTP client for Oracle Fusion Cloud REST APIs"""
    
    def __init__(
        self,
        config: OracleAPIConfig,
        auth_handler: OracleAuthHandler
    ):
        """
        Initialize HTTP client
        
        Args:
            config: OracleAPIConfig instance
            auth_handler: OracleAuthHandler instance
        """
        self.config = config
        self.auth_handler = auth_handler
        self.session = self._create_session()
    
    # ========================================================================
    # Session Management
    # ========================================================================
    
    def _create_session(self) -> requests.Session:
        """
        Create requests session with retry logic
        
        Returns:
            Configured requests.Session
        """
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.config.max_retries,
            backoff_factor=self.config.retry_delay_seconds,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PUT", "PATCH", "DELETE"]
        )
        
        # Mount adapter with retry strategy
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            'Content-Type': self.config.content_type or 'application/json',
            'Accept': self.config.accept_header or 'application/json',
            'User-Agent': 'DataForge-AI/1.0'
        })
        
        return session
    
    # ========================================================================
    # HTTP Methods
    # ========================================================================
    
    def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Make GET request
        
        Args:
            url: Request URL
            params: Query parameters
            headers: Additional headers
            timeout: Request timeout
            
        Returns:
            Response data as dict
        """
        return self._request('GET', url, params=params, headers=headers, timeout=timeout)
    
    def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Make POST request
        
        Args:
            url: Request URL
            data: Request body (JSON)
            params: Query parameters
            headers: Additional headers
            timeout: Request timeout
            
        Returns:
            Response data as dict
        """
        return self._request('POST', url, data=data, params=params, headers=headers, timeout=timeout)
    
    def put(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """Make PUT request"""
        return self._request('PUT', url, data=data, params=params, headers=headers, timeout=timeout)
    
    def patch(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """Make PATCH request"""
        return self._request('PATCH', url, data=data, params=params, headers=headers, timeout=timeout)
    
    def delete(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """Make DELETE request"""
        return self._request('DELETE', url, params=params, headers=headers, timeout=timeout)
    
    # ========================================================================
    # Core Request Method
    # ========================================================================
    
    def _request(
        self,
        method: str,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request with retry logic and error handling
        
        Args:
            method: HTTP method
            url: Request URL
            data: Request body
            params: Query parameters
            headers: Additional headers
            timeout: Request timeout
            
        Returns:
            Response data as dict
            
        Raises:
            Exception: On request failure
        """
        # Get authentication header
        auth_header = self.auth_handler.get_auth_header()
        
        # Merge headers
        request_headers = {**auth_header}
        if headers:
            request_headers.update(headers)
        
        # Use configured timeout if not specified
        if timeout is None:
            timeout = self.config.timeout_seconds
        
        # Log request
        logger.info(f"{method} {url}")
        if data:
            logger.debug(f"Request body: {data}")
        
        start_time = time.time()
        
        try:
            # Make request
            response = self.session.request(
                method=method,
                url=url,
                json=data,
                params=params,
                headers=request_headers,
                timeout=timeout
            )
            
            # Calculate response time
            response_time = time.time() - start_time
            logger.info(f"Response: {response.status_code} ({response_time:.2f}s)")
            
            # Handle response
            response.raise_for_status()
            
            # Parse JSON response
            try:
                response_data = response.json()
            except ValueError:
                # Response is not JSON
                response_data = {
                    'status_code': response.status_code,
                    'content': response.text
                }
            
            return response_data
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
            
            # Try to parse error response
            error_detail = self._parse_error_response(e.response)
            
            raise Exception(
                f"Oracle API error ({e.response.status_code}): {error_detail}"
            )
            
        except requests.exceptions.Timeout as e:
            logger.error(f"Request timeout after {timeout}s")
            raise Exception(f"Request timeout after {timeout}s")
            
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error: {str(e)}")
            raise Exception(f"Connection error: {str(e)}")
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {str(e)}")
            raise Exception(f"Request error: {str(e)}")
    
    # ========================================================================
    # Oracle-Specific Methods
    # ========================================================================
    
    def submit_load_job(
        self,
        payload: Dict[str, Any],
        batch_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Submit data load job to Oracle
        
        Args:
            payload: Data payload to submit
            batch_mode: Whether to use batch mode
            
        Returns:
            Oracle job response
        """
        # Construct URL
        url = self._build_api_url()
        
        # Add batch parameters if needed
        params = {}
        if batch_mode and self.config.supports_batch:
            params['batch'] = 'true'
        
        # Submit job
        logger.info(f"Submitting load job to Oracle: {url}")
        
        response = self.post(url, data=payload, params=params)
        
        return response
    
    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """
        Get Oracle job status
        
        Args:
            job_id: Oracle job ID
            
        Returns:
            Job status information
        """
        # Oracle job status endpoint (example)
        url = f"{self.config.instance_url}/fscmRestApi/resources/latest/ImportBulkData/{job_id}"
        
        logger.info(f"Checking job status: {job_id}")
        
        response = self.get(url)
        
        return response
    
    def query_entities(
        self,
        finder: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Query entities from Oracle
        
        Args:
            finder: Finder name (if required)
            filters: Query filters
            limit: Result limit
            offset: Result offset
            
        Returns:
            Query results
        """
        # Construct URL
        url = self._build_api_url()
        
        # Build query parameters
        params = {
            'limit': limit,
            'offset': offset
        }
        
        if finder and self.config.requires_finder:
            params['finder'] = finder
        
        if filters:
            params.update(filters)
        
        logger.info(f"Querying entities: {url}")
        
        response = self.get(url, params=params)
        
        return response
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def _build_api_url(self) -> str:
        """Build complete API URL from config"""
        base = self.config.instance_url.rstrip('/')
        api_path = (self.config.api_base_path or "/fscmRestApi/resources").strip('/')
        version = self.config.api_version_path or self.config.rest_api_version
        entity = (self.config.api_entity_path or "").strip('/')

        url = f"{base}/{api_path}"
        if version:
            url += f"/{version.strip('/')}"
        if entity:
            url += f"/{entity}"
        return url
    
    def _parse_error_response(self, response: requests.Response) -> str:
        """
        Parse Oracle error response
        
        Args:
            response: Error response
            
        Returns:
            Error message
        """
        try:
            error_data = response.json()
            
            # Oracle error format varies, try common patterns
            if 'title' in error_data:
                return error_data['title']
            elif 'detail' in error_data:
                return error_data['detail']
            elif 'message' in error_data:
                return error_data['message']
            elif 'errorMessage' in error_data:
                return error_data['errorMessage']
            else:
                return str(error_data)
                
        except ValueError:
            return response.text
    
    def close(self):
        """Close HTTP session"""
        self.session.close()
