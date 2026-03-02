/**
 * Authentication Service
 *
 * Provides authentication using AWS Cognito.
 * Falls back to local auth when Cognito is not configured.
 */

import { Amplify } from 'aws-amplify';
import { signIn, signOut, getCurrentUser, fetchAuthSession } from 'aws-amplify/auth';
import awsConfig from '../config/aws-exports';
import { verifyCredentials as verifyLocalCredentials } from '../config/auth';

// Check if Cognito is properly configured
const isCognitoConfigured = () => {
  const poolId = awsConfig.Auth?.Cognito?.userPoolId;
  return poolId && poolId !== 'YOUR_USER_POOL_ID' && !poolId.startsWith('YOUR_');
};

// Initialize Amplify only if Cognito is configured
if (isCognitoConfigured()) {
  Amplify.configure({
    Auth: awsConfig.Auth
  });
  console.log('AWS Cognito initialized');
} else {
  console.log('Using local authentication (Cognito not configured)');
}

/**
 * Sign in user with username and password
 * Uses Cognito if configured, otherwise falls back to local auth
 *
 * @param {string} username - User's username
 * @param {string} password - User's password
 * @returns {Promise<{success: boolean, user?: object, error?: string}>}
 */
export async function login(username, password) {
  // Use Cognito if configured
  if (isCognitoConfigured()) {
    try {
      const result = await signIn({ username, password });

      if (result.isSignedIn) {
        const user = await getCurrentUser();
        return {
          success: true,
          user: {
            username: user.username,
            userId: user.userId
          }
        };
      }

      // Handle additional challenges (MFA, new password required, etc.)
      if (result.nextStep) {
        return {
          success: false,
          nextStep: result.nextStep,
          error: `Additional step required: ${result.nextStep.signInStep}`
        };
      }

      return { success: false, error: 'Sign in failed' };
    } catch (error) {
      console.error('Cognito sign in error:', error);
      return {
        success: false,
        error: getErrorMessage(error)
      };
    }
  }

  // Fallback to local authentication
  try {
    const isValid = await verifyLocalCredentials(username, password);
    if (isValid) {
      return {
        success: true,
        user: { username }
      };
    }
    return { success: false, error: 'Invalid username or password' };
  } catch (error) {
    console.error('Local auth error:', error);
    return { success: false, error: 'Authentication failed' };
  }
}

/**
 * Sign out the current user
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export async function logout() {
  if (isCognitoConfigured()) {
    try {
      await signOut();
      return { success: true };
    } catch (error) {
      console.error('Sign out error:', error);
      return { success: false, error: error.message };
    }
  }

  // Local logout - just clear storage
  return { success: true };
}

/**
 * Get the current authenticated user
 * @returns {Promise<{isAuthenticated: boolean, user?: object}>}
 */
export async function getAuthenticatedUser() {
  if (isCognitoConfigured()) {
    try {
      const user = await getCurrentUser();
      return {
        isAuthenticated: true,
        user: {
          username: user.username,
          userId: user.userId
        }
      };
    } catch (error) {
      return { isAuthenticated: false };
    }
  }

  // Check local storage for local auth
  const isAuth = localStorage.getItem('isAuthenticated') === 'true';
  const username = localStorage.getItem('username');
  return {
    isAuthenticated: isAuth,
    user: isAuth ? { username } : undefined
  };
}

/**
 * Get the current session token for API calls
 * @returns {Promise<string|null>}
 */
export async function getAuthToken() {
  if (isCognitoConfigured()) {
    try {
      const session = await fetchAuthSession();
      return session.tokens?.idToken?.toString() || null;
    } catch (error) {
      console.error('Error fetching auth token:', error);
      return null;
    }
  }

  // No token for local auth
  return null;
}

/**
 * Check if user is authenticated
 * @returns {Promise<boolean>}
 */
export async function isAuthenticated() {
  const result = await getAuthenticatedUser();
  return result.isAuthenticated;
}

/**
 * Get user-friendly error message from Cognito errors
 * @param {Error} error - Cognito error
 * @returns {string}
 */
function getErrorMessage(error) {
  const errorMessages = {
    'UserNotFoundException': 'User not found',
    'NotAuthorizedException': 'Invalid username or password',
    'UserNotConfirmedException': 'Please verify your email first',
    'PasswordResetRequiredException': 'Password reset required',
    'InvalidPasswordException': 'Password does not meet requirements',
    'TooManyRequestsException': 'Too many attempts. Please try again later',
    'LimitExceededException': 'Too many attempts. Please try again later',
    'NetworkError': 'Network error. Please check your connection'
  };

  return errorMessages[error.name] || error.message || 'Authentication failed';
}

/**
 * Check if we're using Cognito or local auth
 * @returns {boolean}
 */
export function isUsingCognito() {
  return isCognitoConfigured();
}
