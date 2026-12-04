begin;
insert into auth.users (id, email) values ('00000000-0000-0000-0000-0000000000f1', 'new@example.com');
do $$
begin
  perform tests.login('00000000-0000-0000-0000-0000000000f1');
  perform public.register_role('Nueva Compradora', 'buyer', '{"budget": 150000}', 'new@example.com', '+18095550000');
  perform tests.ok(exists (select 1 from public.user_roles where user_id = auth.uid() and role = 'buyer' and verification_status = 'pending'),
                   'sign-up creates a pending buyer role');
  perform tests.ok((select phone from public.profile_contacts where user_id = auth.uid()) = '+18095550000', 'user reads own contact');
  perform tests.throws($q$select public.register_role('X Y', 'admin')$q$, 'role_not_self_assignable', 'cannot make yourself admin');
  perform tests.ok((select count(*) from public.profile_contacts) = 1, 'cannot read anyone else''s phone or email');
  perform tests.ok((select count(*) from public.profiles) >= 9, 'public profile names are visible');
  perform tests.throws($q$update public.user_roles set verification_status = 'verified'$q$, 'permission denied', 'cannot self-verify');
  perform tests.throws($q$insert into public.organizations (name, kind, created_by, verification_status) values ('Fake Bank', 'bank', auth.uid(), 'verified')$q$,
                       'row-level security', 'cannot create a pre-verified organization');
end $$;
rollback;
