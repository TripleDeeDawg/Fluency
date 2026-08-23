/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Optional CDN/Storage origin for /audio/* (no trailing slash), used on Vercel. */
  readonly VITE_AUDIO_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
