import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

// The anon key is meant to be public; Row Level Security on the trials table is what protects the data.
export const supabaseConfigError =
  !url || !anonKey
    ? 'Sign-in is not configured. Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY, then restart the app.'
    : null

export const supabase = supabaseConfigError ? null : createClient(url, anonKey)
