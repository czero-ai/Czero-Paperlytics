/**
 * Authentication Service
 *
 * Provides authentication using AWS Cognito.
 * Configuration loaded from aws-exports.js
 */

import { Amplify } from 'aws-amplify';
import { signIn, signOut, signUp as cognitoSignUp, confirmSignUp as cognitoConfirmSignUp, getCurrentUser, fetchAuthSession } from 'aws-amplify/auth';
import awsConfig from '../config/aws-exports';

// Debug: Log raw awsConfig
console.log('Raw awsConfig:', JSON.stringify(awsConfig, null, 2));

// Cognito User Pool ID format: us-east-2_XXXXXXXX (region_id)
// Cognito Client ID format: alphanumeric string like 6ed6r31sgn80u7bscu3u5q6ndu
const COGNITO_USER_POOL_ID = 'us-east-2_tEs8nS25e';
const COGNITO_CLIENT_ID = '6ed6r31sgn80u7bscu3u5q6ndu';

// Use values from aws-exports if available, otherwise use defaults
const userPoolId = awsConfig?.Auth?.Cognito?.userPoolId || COGNITO_USER_POOL_ID;
const userPoolClientId = awsConfig?.Auth?.Cognito?.userPoolClientId || COGNITO_CLIENT_ID;

// Validate: Pool ID should contain underscore (region_xxx format)
const finalUserPoolId = userPoolId.includes('_') ? userPoolId : COGNITO_USER_POOL_ID;
const finalUserPoolClientId = !userPoolClientId.includes('_') ? userPoolClientId : COGNITO_CLIENT_ID;

console.log('Final Cognito config:', { userPoolId: finalUserPoolId, userPoolClientId: finalUserPoolClientId });

// Build Cognito configuration for Amplify v6
const cognitoConfig = {
  Auth: {
    Cognito: {
      userPoolId: userPoolId,
      userPoolClientId: userPoolClientId,
      loginWith: {
        username: true,
        email: false,
        phone: false
      }
    }
  }
};

// Initialize Amplify
Amplify.configure(cognitoConfig);
console.log('Amplify configured with Cognito');

/**
 * Sign in user with username and password via Cognito
 *
 * @param {string} username - User's username
 * @param {string} password - User's password
 * @returns {Promise<{success: boolean, user?: object, error?: string}>}
 */
export async function login(username, password) {
  console.log('Attempting login for user:', username);

  try {
    // Sign out any existing user first
    try {
      await signOut();
    } catch (e) {
      // Ignore signout errors - user might not be signed in
    }

    const result = await signIn({ username, password });
    console.log('Sign in result:', result);

    if (result.isSignedIn) {
      const user = await getCurrentUser();
      console.log('User signed in:', user);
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
      console.log('Additional step required:', result.nextStep);

      // Handle NEW_PASSWORD_REQUIRED challenge
      if (result.nextStep.signInStep === 'CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED') {
        return {
          success: false,
          nextStep: result.nextStep,
          error: 'You need to set a new password. Please contact administrator.'
        };
      }

      return {
        success: false,
        nextStep: result.nextStep,
        error: `Additional step required: ${result.nextStep.signInStep}`
      };
    }

    return { success: false, error: 'Sign in failed' };
  } catch (error) {
    console.error('Cognito sign in error:', error);
    console.error('Error name:', error.name);
    console.error('Error message:', error.message);
    return {
      success: false,
      error: getErrorMessage(error)
    };
  }
}

/**
 * Sign up a new user with Cognito
 *
 * @param {string} username - User's chosen username
 * @param {string} email - User's email address
 * @param {string} password - User's password
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export async function signUp(username, email, password) {
  console.log('Attempting sign up for user:', username);

  try {
    const result = await cognitoSignUp({
      username,
      password,
      options: {
        userAttributes: {
          email
        }
      }
    });

    console.log('Sign up result:', result);

    return {
      success: true,
      isConfirmed: result.isSignUpComplete,
      nextStep: result.nextStep
    };
  } catch (error) {
    console.error('Cognito sign up error:', error);
    return {
      success: false,
      error: getSignUpErrorMessage(error)
    };
  }
}

/**
 * Confirm sign up with verification code
 *
 * @param {string} username - User's username
 * @param {string} confirmationCode - Verification code from email
 * @returns {Promise<{success: boolean, error?: string}>}
 */
export async function confirmSignUp(username, confirmationCode) {
  console.log('Confirming sign up for user:', username);

  try {
    const result = await cognitoConfirmSignUp({
      username,
      confirmationCode
    });

    console.log('Confirm sign up result:', result);

    return {
      success: true,
      isConfirmed: result.isSignUpComplete
    };
  } catch (error) {
    console.error('Confirm sign up error:', error);
    return {
      success: false,
      error: getSignUpErrorMessage(error)
    };
  }
}

/**
 * Get user-friendly error message for sign up errors
 * @param {Error} error - Cognito error
 * @returns {string}
 */
function getSignUpErrorMessage(error) {
  const errorMessages = {
    'UsernameExistsException': 'Username already exists',
    'InvalidPasswordException': 'Password does not meet requirements',
    'InvalidParameterException': 'Invalid email or username format',
    'CodeMismatchException': 'Invalid verification code',
    'ExpiredCodeException': 'Verification code has expired',
    'TooManyRequestsException': 'Too many attempts. Please try again later',
    'LimitExceededException': 'Too many attempts. Please try again later',
    'NetworkError': 'Network error. Please check your connection'
  };

  return errorMessages[error.name] || error.message || 'Sign up failed';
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
    'NetworkError': 'Network error. Please check your connection',
    'InvalidParameterException': 'Invalid parameters provided'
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
