import { defineConfig, loadEnv } from 'vite';

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  // Load env file based on `mode` in the current working directory.
  const env = loadEnv(mode, process.cwd(), '');

  return {
    // Expose standard VITE_ prefixes as well as GOOGLE_, BACKEND_, and API_ prefixes
    envPrefix: ['VITE_', 'BACKEND_', 'API_', 'GOOGLE_'],
    define: {
      'import.meta.env.BACKEND_URL': JSON.stringify(env.BACKEND_URL || process.env.BACKEND_URL || ''),
      'import.meta.env.API_URL': JSON.stringify(env.API_URL || process.env.API_URL || ''),
      'import.meta.env.VITE_GOOGLE_CLIENT_ID': JSON.stringify(
        env.VITE_GOOGLE_CLIENT_ID ||
        env.GOOGLE_CLIENT_ID ||
        process.env.VITE_GOOGLE_CLIENT_ID ||
        process.env.GOOGLE_CLIENT_ID ||
        ''
      ),
      'import.meta.env.GOOGLE_CLIENT_ID': JSON.stringify(
        env.VITE_GOOGLE_CLIENT_ID ||
        env.GOOGLE_CLIENT_ID ||
        process.env.VITE_GOOGLE_CLIENT_ID ||
        process.env.GOOGLE_CLIENT_ID ||
        ''
      ),
    },
  };
});
