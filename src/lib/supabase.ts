import { createClient, type SupabaseClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL?.trim() ?? ''
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY?.trim() ?? ''

export const supabaseConfigured = Boolean(url && anonKey)

const authOptions = {
  flowType: 'pkce' as const,
  detectSessionInUrl: true,
  persistSession: true,
  autoRefreshToken: true,
}

/**
 * Never call createClient with empty strings — supabase-js throws and whitescreens the app.
 * When env vars are missing (common on a fresh Vercel deploy), use a disabled placeholder client.
 */
function createSupabaseClient(): SupabaseClient {
  if (!supabaseConfigured) {
    console.warn(
      'Missing VITE_SUPABASE_URL or VITE_SUPABASE_ANON_KEY. Auth and cloud sync are disabled.',
    )
    return createClient('https://placeholder.supabase.co', 'public-anon-key', {
      auth: {
        persistSession: false,
        autoRefreshToken: false,
        detectSessionInUrl: false,
      },
    })
  }

  return createClient(url, anonKey, { auth: authOptions })
}

export const supabase = createSupabaseClient()
