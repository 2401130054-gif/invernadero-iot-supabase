-- Pega todo esto en Supabase -> SQL Editor -> Run

-- 1. Tabla de historico
create table if not exists historico_invernadero (
  id_registro     bigint generated always as identity primary key,
  id_nodo         varchar(50)  not null,
  temperatura_amb numeric(5,2),
  humedad_amb     numeric(5,2),
  humedad_suelo   numeric(5,2),
  estado_bomba    smallint     not null check (estado_bomba in (0, 1)),
  fecha_registro  timestamptz  not null default now()
);

create index if not exists idx_historico_fecha
  on historico_invernadero (fecha_registro desc);

-- 2. Seguridad (Row Level Security)
alter table historico_invernadero enable row level security;

-- La Pico (clave anon / publishable) puede insertar
create policy "pico_insert" on historico_invernadero
  for insert to anon with check (true);

-- Opcional: permite leer con la clave anon (para probar con GET o Postman)
create policy "lectura_publica" on historico_invernadero
  for select to anon using (true);

-- 3. Comentarios para el diccionario de datos
comment on table historico_invernadero is 'Historico de lecturas del invernadero enviadas por la Pico 2 W.';
comment on column historico_invernadero.estado_bomba is 'Estado de la bomba: 0 = apagada, 1 = encendida.';
comment on column historico_invernadero.fecha_registro is 'Marca de tiempo generada por el servidor al insertar.';

-- 4. Consulta para verificar los registros
select * from historico_invernadero order by fecha_registro desc limit 10;

-- Permisos de la tabla para el rol anon
grant usage on schema public to anon;
grant insert, select on public.historico_invernadero to anon;
