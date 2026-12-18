# SmartFarm voice dashboard

This is the Netlify frontend for the Flask API on the backend branch. Run npm ci and npm run build. Serve the dist directory over HTTP for local testing. The build uses the Railway service by default. Set VITE_API_BASE_URL to the API origin to override it, e.g. http://127.0.0.1:5000 for a local Flask server.

Use admin and the Railway BACKEND_API_KEY at the sign-in prompt. Never put the password in Netlify build variables. Credentials stay in memory until reload or sign-out. Refresh Sensors manually writes simulated readings to the selected backend.

Voice input requires microphone access in a compatible browser over HTTPS or localhost. Typed commands are also available.
