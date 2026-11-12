# SiTAbia frontend

React + Vite frontend for the SiTAbia chili-leaf classifier.

## Run locally

1. Start the FastAPI backend from `backend/`.
2. Copy `.env.example` to `.env.local` and set `VITE_API_BASE_URL` to the backend URL.
3. From this folder, run:

   ```powershell
   npm install
   npm run dev
   ```

4. Open the Vite URL shown in the terminal.

The browser sends uploaded images to `POST /predict?with_gpt=true` and checks
`GET /health`. Keep the OpenAI API key in the backend `.env`; never put it in
frontend environment variables. The backend must allow the frontend's origin in
`ALLOWED_ORIGINS` for browser requests to work.

Article content is read from `src/data/articles.json`; local cover images are
stored in `src/assets/articles/`. Article routes use the `#/articles` and
`#/article/<slug>` hash URLs.

Article covers use real photographs sourced from Wikimedia Commons. Source,
photographer, and license credits appear below the cover on each article detail
page; the image mapping and license details are maintained in `src/data/articles.js`.

Successful scan history is stored locally in the browser's IndexedDB, including
a resized WebP preview and the API response. The latest 20 scans are retained;
history is not synced to other devices.
