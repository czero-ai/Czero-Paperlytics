/**
 * AWS Configuration
 *
 * This file contains AWS service configuration.
 * Replace placeholder values with your actual AWS resource IDs.
 *
 * For local development, you can use environment variables via .env file.
 * For production, set these in Amplify Console > Environment Variables.
 */

const awsConfig = {
  // AWS Region
  region: import.meta.env.VITE_AWS_REGION || 'us-east-2',

  // Cognito Configuration
  // IMPORTANT: Values are hardcoded to prevent env variable mix-ups
  // userPoolId format: region_XXXXXXXX
  // userPoolClientId format: alphanumeric string
  Auth: {
    Cognito: {
      userPoolId: 'us-east-2_tEs8nS25e',
      userPoolClientId: '6ed6r31sgn80u7bscu3u5q6ndu',
      signUpVerificationMethod: 'code',
    }
  },

  // API Gateway Configuration (Phase 2)
  API: {
    REST: {
      SensorAPI: {
        endpoint: import.meta.env.VITE_API_ENDPOINT || 'https://your-api-id.execute-api.us-east-1.amazonaws.com/prod',
        region: import.meta.env.VITE_AWS_REGION || 'us-east-1'
      }
    }
  },

  // WebSocket Configuration (Phase 3 - Optional)
  WebSocket: {
    endpoint: import.meta.env.VITE_WS_ENDPOINT || 'wss://your-ws-api.execute-api.us-east-1.amazonaws.com/prod'
  }
};

export default awsConfig;

/**
 * Environment variable template for .env file:
 *
 * VITE_AWS_REGION=us-east-1
 * VITE_COGNITO_USER_POOL_ID=us-east-1_XXXXXXXXX
 * VITE_COGNITO_CLIENT_ID=XXXXXXXXXXXXXXXXXXXXXXXXXX
 * VITE_API_ENDPOINT=https://xxxxxx.execute-api.us-east-1.amazonaws.com/prod
 * VITE_WS_ENDPOINT=wss://xxxxxx.execute-api.us-east-1.amazonaws.com/prod
 */
