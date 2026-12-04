-- Test helpers (local only): act as a user, assert, expect errors.
create schema if not exists tests;
grant usage on schema tests to anon, authenticated;

create or replace function tests.login(p_user uuid) returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claim.sub', p_user::text, true);
  perform set_config('role', 'authenticated', true);
end $$;

create or replace function tests.as_anon() returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claim.sub', '', true);
  perform set_config('role', 'anon', true);
end $$;

create or replace function tests.as_system() returns void language plpgsql as $$
begin
  perform set_config('role', session_user, true);
  perform set_config('request.jwt.claim.sub', '', true);
end $$;

create or replace function tests.ok(p_cond boolean, p_what text) returns void language plpgsql as $$
begin
  if p_cond is not true then raise exception 'FAILED: %', p_what; end if;
  raise notice 'ok - %', p_what;
end $$;

create or replace function tests.throws(p_sql text, p_msg text, p_what text) returns void language plpgsql as $$
declare
  v_ran boolean := false;
begin
  begin
    execute p_sql;
    v_ran := true;
  exception when others then
    if position(p_msg in sqlerrm) = 0 then
      raise exception 'FAILED: % (expected "%", got "%")', p_what, p_msg, sqlerrm;
    end if;
  end;
  if v_ran then raise exception 'FAILED: % (expected "%", but it succeeded)', p_what, p_msg; end if;
  raise notice 'ok - %', p_what;
end $$;

grant execute on all functions in schema tests to anon, authenticated;
