/**
 * AirSense — Native Google Identity Services (GIS) ID Token Authentication Helper
 * 
 * Requests authentic Google ID Token (JWT) directly from Google Identity Services
 * for server-side cryptographic verification by FastAPI backend.
 */

export interface GoogleAuthResult {
  idToken: string;
}

/**
 * Loads the official Google Identity Services client script dynamically.
 */
function loadGoogleGsiScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if ((window as any).google?.accounts?.id) {
      resolve();
      return;
    }
    const existing = document.getElementById('google-gsi-script');
    if (existing) {
      existing.addEventListener('load', () => resolve());
      existing.addEventListener('error', () => reject(new Error('Failed to load Google Identity Services SDK')));
      return;
    }
    const script = document.createElement('script');
    script.id = 'google-gsi-script';
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.defer = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('Failed to load Google Identity Services SDK'));
    document.head.appendChild(script);
  });
}

/**
 * Authenticates user via Google Identity Services and resolves with verified Google ID token.
 */
export async function authenticateWithGoogle(): Promise<GoogleAuthResult> {
  const googleClientId =
    import.meta.env.VITE_GOOGLE_CLIENT_ID ||
    import.meta.env.GOOGLE_CLIENT_ID;

  if (!googleClientId || typeof googleClientId !== 'string' || !googleClientId.trim()) {
    throw new Error(
      'Google Sign-In is not configured. Please define VITE_GOOGLE_CLIENT_ID in your environment variables.'
    );
  }

  await loadGoogleGsiScript();
  const google = (window as any).google;
  if (!google?.accounts?.id) {
    throw new Error('Google Identity Services SDK is unavailable.');
  }

  return new Promise((resolve, reject) => {
    try {
      google.accounts.id.initialize({
        client_id: googleClientId.trim(),
        callback: (response: any) => {
          if (response?.credential && typeof response.credential === 'string') {
            resolve({ idToken: response.credential });
          } else {
            reject(new Error('Google did not return a valid identity credential.'));
          }
        },
        auto_select: false,
        cancel_on_tap_outside: true,
      });

      // Render a temporary hidden Google button or prompt for one-tap/popup
      google.accounts.id.prompt((notification: any) => {
        if (notification.isNotDisplayed()) {
          // If One Tap is not displayed (e.g. suppressed in browser), fallback to standard prompt
          const reason = notification.getNotDisplayedReason();
          console.warn(`[AirSense Auth] Google prompt not displayed: ${reason}`);
          
          // Trigger programmatic click on a hidden rendered button to force popup
          const hiddenDiv = document.createElement('div');
          hiddenDiv.style.position = 'fixed';
          hiddenDiv.style.top = '-9999px';
          hiddenDiv.style.left = '-9999px';
          hiddenDiv.style.visibility = 'hidden';
          document.body.appendChild(hiddenDiv);

          google.accounts.id.renderButton(hiddenDiv, {
            type: 'standard',
            theme: 'outline',
            size: 'large',
            click_listener: () => {},
          });

          const button = hiddenDiv.querySelector('div[role=button]') as HTMLElement;
          if (button) {
            button.click();
          } else {
            reject(new Error('Google Sign-In prompt could not be displayed. Please check popup blockers.'));
          }

          setTimeout(() => {
            if (document.body.contains(hiddenDiv)) {
              document.body.removeChild(hiddenDiv);
            }
          }, 30000);
        } else if (notification.isSkippedMoment()) {
          const reason = notification.getSkippedReason();
          if (reason === 'user_cancel') {
            reject(new Error('Google sign-in was cancelled.'));
          }
        } else if (notification.isDismissedMoment()) {
          const reason = notification.getDismissedReason();
          if (reason === 'credential_returned') {
            // Success, callback handled above
          } else if (reason === 'cancel_on_tap_outside' || reason === 'user_cancel') {
            reject(new Error('Google sign-in was cancelled.'));
          }
        }
      });
    } catch (err: any) {
      reject(new Error(err.message || 'Google sign-in initialization failed.'));
    }
  });
}
