"""
Auth0 Token Validation Service
Validates Auth0-issued RS256 JWTs using JWKS endpoint.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import jwt
from jwt import PyJWKClient

logger = logging.getLogger(__name__)


@dataclass
class Auth0UserInfo:
    """Extracted user info from Auth0 token claims."""
    sub: str            # Auth0 user ID (e.g. "auth0|abc123" or "google-oauth2|123")
    email: str
    name: str
    picture: Optional[str]
    auth_provider: str  # "auth0", "microsoft", "google"


class Auth0Service:
    """Validates Auth0 access tokens using JWKS (RS256)."""

    def __init__(
        self,
        domain: str,
        api_identifier: str,
        issuer: str,
        algorithms: str = "RS256",
    ):
        self.domain = domain
        self.api_identifier = api_identifier
        self.issuer = issuer
        self.algorithms = [a.strip() for a in algorithms.split(",")]
        self._jwks_client = PyJWKClient(
            f"https://{domain}/.well-known/jwks.json",
            cache_keys=True,
            lifespan=3600,
        )

    def validate_token(self, token: str) -> dict:
        """
        Validate an Auth0 access token.
        Returns the decoded payload on success, raises on failure.
        """
        signing_key = self._jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=self.algorithms,
            audience=self.api_identifier,
            issuer=self.issuer,
        )
        return payload

    @staticmethod
    def extract_user_info(payload: dict) -> Auth0UserInfo:
        """
        Extract user info from token claims.
        Detects auth provider from the 'sub' prefix.
        """
        sub = payload.get("sub", "")
        email = (
            payload.get("email")
            or payload.get(f"{payload.get('iss', '')}email", "")
            or ""
        )
        name = payload.get("name") or payload.get("nickname") or email.split("@")[0]
        picture = payload.get("picture")

        # Detect provider from sub prefix
        if sub.startswith("google-oauth2|"):
            auth_provider = "google"
        elif sub.startswith("waad|") or sub.startswith("windowslive|"):
            auth_provider = "microsoft"
        elif sub.startswith("samlp|"):
            auth_provider = "saml"
        else:
            auth_provider = "auth0"

        return Auth0UserInfo(
            sub=sub,
            email=email,
            name=name,
            picture=picture,
            auth_provider=auth_provider,
        )
