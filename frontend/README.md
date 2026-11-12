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
