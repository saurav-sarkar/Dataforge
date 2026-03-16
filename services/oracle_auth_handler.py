"""
Oracle Auth Handler
Handles authentication with Oracle Fusion Cloud APIs
Supports: OAuth 2.0, Basic Auth, Token Auth
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import requests
import base64
import logging

from src.models.oracle_models import OracleAPIConfig

logger = logging.getLogger(__name__)


class OracleAuthHandler:
    """Handler for Oracle API authentication"""
    
    def __init__(self, config: OracleAPIConfig):
        """
        Initialize auth handler
        
        Args:
            config: OracleAPIConfig instance
        """
        self.config = config
        self.token = None
        self.token_expires_at = None
    
    # ========================================================================
    # Main Authentication Method
    # ========================================================================
    
    def authenticate(self, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Authenticate with Oracle API
        
        Args:
            force_refresh: Force token refresh even if current token is valid
            
        Returns:
            Dict with authentication result:
            {
                'success': bool,
                'token': str or None,
                'expires_in': int or None,
                'message': str,
                'error': dict or None
            }
        """
        # Check if we have a valid token
        if not force_refresh and self._is_token_valid():
            return {
                'success': True,
                'token': self.token,
                'message': 'Using existing valid token'
            }
        
        # Authenticate based on auth type
        if self.config.auth_type == 'OAUTH':
            return self._authenticate_oauth()
        elif self.config.auth_type == 'BASIC':
            return self._authenticate_basic()
        elif self.config.auth_type == 'TOKEN':
            return self._authenticate_token()
        else:
            return {
                'success': False,
                'message': f"Unsupported auth type: {self.config.auth_type}",
                'error': {'auth_type': self.config.auth_type}
            }
    
    # ========================================================================
    # OAuth 2.0 Authentication
    # ========================================================================
    
    def _authenticate_oauth(self) -> Dict[str, Any]:
        """
        Authenticate using OAuth 2.0 Client Credentials flow
        
        Returns:
            Authentication result
        """
        try:
            # Decrypt credentials
            from services.oracle_encryption_utils import decrypt_value
            
            client_id = self.config.client_id
            client_secret = decrypt_value(self.config.client_secret_encrypted) if self.config.client_secret_encrypted else None
            
            if not client_id or not client_secret:
                return {
                    'success': False,
                    'message': 'Missing OAuth client credentials',
                    'error': {'missing': 'client_id or client_secret'}
                }
            
            # Prepare token request
            token_url = self.config.auth_url or f"{self.config.instance_url}/oauth/token"
            
            data = {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret
            }
            
            if self.config.scope:
                data['scope'] = self.config.scope
            
            # Make token request
            logger.info(f"Requesting OAuth token from {token_url}")
            
            response = requests.post(
                token_url,
                data=data,
                timeout=30
            )
            
            response.raise_for_status()
            
            # Parse response
            token_data = response.json()
            
            self.token = f"Bearer {token_data.get('access_token')}"
            expires_in = token_data.get('expires_in', self.config.token_expiry_seconds)
            
            if expires_in:
                self.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            
            logger.info(f"OAuth authentication successful, token expires in {expires_in}s")
            
            return {
                'success': True,
                'token': self.token,
                'expires_in': expires_in,
                'message': 'OAuth authentication successful'
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OAuth authentication failed: {str(e)}")
            return {
                'success': False,
                'message': f'OAuth authentication failed: {str(e)}',
                'error': {
                    'exception': type(e).__name__,
                    'message': str(e),
                    'response': e.response.text if hasattr(e, 'response') and e.response else None
                }
            }
        except Exception as e:
            logger.error(f"OAuth authentication error: {str(e)}")
            return {
                'success': False,
                'message': f'OAuth authentication error: {str(e)}',
                'error': {'exception': type(e).__name__, 'message': str(e)}
            }
    
    # ========================================================================
    # Basic Authentication
    # ========================================================================
    
    def _authenticate_basic(self) -> Dict[str, Any]:
        """
        Prepare Basic Authentication credentials
        
        Returns:
            Authentication result
        """
        try:
            # Decrypt credentials
            from services.oracle_encryption_utils import decrypt_value
            
            username = self.config.username
            password = decrypt_value(self.config.password_encrypted) if self.config.password_encrypted else None
            
            if not username or not password:
                return {
                    'success': False,
                    'message': 'Missing Basic Auth credentials',
                    'error': {'missing': 'username or password'}
                }
            
            # Create Basic Auth token
            credentials = f"{username}:{password}"
            credentials_bytes = credentials.encode('ascii')
            base64_credentials = base64.b64encode(credentials_bytes).decode('ascii')
            
            self.token = f"Basic {base64_credentials}"
            self.token_expires_at = None  # Basic auth doesn't expire
            
            logger.info(f"Basic authentication prepared for user: {username}")
            
            return {
                'success': True,
                'token': self.token,
                'message': 'Basic authentication credentials prepared'
            }
            
        except Exception as e:
            logger.error(f"Basic authentication error: {str(e)}")
            return {
                'success': False,
                'message': f'Basic authentication error: {str(e)}',
                'error': {'exception': type(e).__name__, 'message': str(e)}
            }
    
    # ========================================================================
    # Token Authentication
    # ========================================================================
    
    def _authenticate_token(self) -> Dict[str, Any]:
        """
        Use pre-configured token (API Key, Bearer Token, etc.)
        
        Returns:
            Authentication result
        """
        try:
            # Decrypt token
            from services.oracle_encryption_utils import decrypt_value
            
            if not self.config.client_secret_encrypted:
                return {
                    'success': False,
                    'message': 'Missing API token',
                    'error': {'missing': 'client_secret (used for token)'}
                }
            
            token = decrypt_value(self.config.client_secret_encrypted)
            
            # Format token (add Bearer prefix if not present)
            if not token.startswith('Bearer '):
                self.token = f"Bearer {token}"
            else:
                self.token = token
            
            self.token_expires_at = None  # Static tokens don't expire (unless configured)
            
            logger.info("Token authentication configured")
            
            return {
                'success': True,
                'token': self.token,
                'message': 'Token authentication configured'
            }
            
        except Exception as e:
            logger.error(f"Token authentication error: {str(e)}")
            return {
                'success': False,
                'message': f'Token authentication error: {str(e)}',
                'error': {'exception': type(e).__name__, 'message': str(e)}
            }
    
    # ========================================================================
    # Token Management
    # ========================================================================
    
    def _is_token_valid(self) -> bool:
        """
        Check if current token is valid
        
        Returns:
            True if token exists and is not expired
        """
        if not self.token:
            return False
        
        # Basic auth and static tokens don't expire
        if self.config.auth_type in ['BASIC', 'TOKEN']:
            return True
        
        # Check OAuth token expiration
        if self.token_expires_at:
            # Add 60 second buffer to avoid edge cases
            return datetime.utcnow() < (self.token_expires_at - timedelta(seconds=60))
        
        return True
    
    def get_auth_header(self) -> Dict[str, str]:
        """
        Get authorization header for requests
        
        Returns:
            Dict with Authorization header
        """
        if not self._is_token_valid():
            # Token missing or expired — authenticate (or re-authenticate)
            auth_result = self.authenticate(force_refresh=True)
            if not auth_result['success']:
                raise Exception(f"Authentication failed: {auth_result['message']}")
        
        return {
            'Authorization': self.token
        }
    
    def refresh_token(self) -> Dict[str, Any]:
        """
        Force refresh the authentication token
        
        Returns:
            Authentication result
        """
        return self.authenticate(force_refresh=True)
    
    # ========================================================================
    # Utility Methods
    # ========================================================================
    
    def get_token_info(self) -> Dict[str, Any]:
        """
        Get information about current token
        
        Returns:
            Dict with token information
        """
        return {
            'has_token': self.token is not None,
            'auth_type': self.config.auth_type,
            'is_valid': self._is_token_valid(),
            'expires_at': self.token_expires_at.isoformat() if self.token_expires_at else None,
            'seconds_until_expiry': (
                int((self.token_expires_at - datetime.utcnow()).total_seconds())
                if self.token_expires_at and self.token_expires_at > datetime.utcnow()
                else None
            )
        }
