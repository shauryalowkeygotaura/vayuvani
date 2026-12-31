-- 006: Row Level Security for the base tables from 001, matching 002 to 005.
-- The GitHub jobs use the service_role key, which is not affected.
ALTER TABLE IF EXISTS public.stations      ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.aqi_readings  ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.advisory_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.neighborhoods ENABLE ROW LEVEL SECURITY;

-- Check: every row should say true.
SELECT relname AS table_name, relrowsecurity AS protected
FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' ORDER BY 1;
