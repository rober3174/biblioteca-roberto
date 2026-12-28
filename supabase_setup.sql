-- Ejecutar una sola vez en el SQL Editor de Supabase.
-- Este proyecto usa SUPABASE_KEY con permisos públicos, por lo que la tabla
-- necesita acceso y políticas para el rol anon.

alter table public.libros enable row level security;

grant select, insert, update, delete on table public.libros to anon;
grant usage, select on sequence public.libros_id_seq to anon;

drop policy if exists "libros_anon_select" on public.libros;
create policy "libros_anon_select"
on public.libros for select
to anon
using (true);

drop policy if exists "libros_anon_insert" on public.libros;
create policy "libros_anon_insert"
on public.libros for insert
to anon
with check (true);

drop policy if exists "libros_anon_update" on public.libros;
create policy "libros_anon_update"
on public.libros for update
to anon
using (true)
with check (true);

drop policy if exists "libros_anon_delete" on public.libros;
create policy "libros_anon_delete"
on public.libros for delete
to anon
using (true);
