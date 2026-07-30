/// <reference types="vite/client" />

interface ImportMetaEnv {
  /**
   * Absolute base URL of the backend, e.g. "https://tax-easy.onrender.com".
   * Leave unset when the backend serves this build itself (single-service deploy)
   * or during local development, where Vite proxies /api to localhost:8000.
   */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
