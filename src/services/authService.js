/**
 * Authentication Service
 *
 * Provides authentication using AWS Cognito only.
 */

import { Amplify } from 'aws-amplify';
import { signIn, signOut, getCurrentUser, fetchAuthSession } from 'aws-amplify/auth';
import awsConfig from '../config/aws-exports';

// Initialize Amplify with Cognito configuration
Amplify.configure({
  Auth: awsConfig.Auth
});

/**
 * Sign in user with username and password via Cognito
 *
 * @param {string} username - User's username
 * @param {string} password - User's password
 * @returns {Promise<{success: boolean, user?: object, error?: string}>}
 */
export async function login(username, password) {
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

/**
 * Sign out the current user
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export async function logout() {
  try {
    await signOut();
    return { success: true };
  } catch (error) {
    console.error('Sign out error:', error);
    return { success: false, error: error.message };
  }
}

/**
 * Get the current authenticated user
 * @returns {Promise<{isAuthenticated: boolean, user?: object}>}
 */
export async function getAuthenticatedUser() {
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

/**
 * Get the current session token for API calls
 * @returns {Promise<string|null>}
 */
export async function getAuthToken() {
  try {
    const session = await fetchAuthSession();
    return session.tokens?.idToken?.toString() || null;
  } catch (error) {
    console.error('Error fetching auth token:', error);
    return null;
  }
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
 * Check if we're using Cognito
 * @returns {boolean}
 */
export function isUsingCognito() {
  return true;
}
