// ═══════════════════════════════════════════════════════════
// DataForge AI — Auth0 SPA SDK Wrapper
// Authorization Code Flow with PKCE
// ═══════════════════════════════════════════════════════════

import { Auth0Client } from '@auth0/auth0-spa-js'

export interface AuthConfig {
  auth0_enabled: boolean
  auth0_domain: string
  auth0_client_id: string
  auth0_audience: string
  local_login_enabled: boolean
}

let client: Auth0Client | null = null

/**
 * Get or create the Auth0 SPA client singleton.
 */
export async function getAuth0Client(config: AuthConfig): Promise<Auth0Client> {
  if (client) return client

  client = new Auth0Client({
    domain: config.auth0_domain,
    clientId: config.auth0_client_id,
    authorizationParams: {
      audience: config.auth0_audience,
      redirect_uri: window.location.origin,
    },
  })

  return client
}

/**
 * Redirect to Auth0 Universal Login page.
 */
export async function loginWithRedirect(auth0: Auth0Client): Promise<void> {
  await auth0.loginWithRedirect({
    authorizationParams: {
      redirect_uri: window.location.origin,
    },
  })
}

/**
 * Handle the Auth0 callback after redirect.
 * Returns the Auth0 access token for exchange with DASM backend.
 */
export async function handleCallback(auth0: Auth0Client): Promise<string> {
  await auth0.handleRedirectCallback()
  const token = await auth0.getTokenSilently()
  // Clean up URL params (code, state)
  window.history.replaceState({}, document.title, window.location.pathname)
  return token
}

/**
 * Check if the current URL has Auth0 callback parameters.
 */
export function hasAuthCallback(): boolean {
  const params = new URLSearchParams(window.location.search)
  return params.has('code') && params.has('state')
}
