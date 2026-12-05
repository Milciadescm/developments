-- Public bucket for listing photos. Path: listings/<listing_id>/<n>-<file>.
-- Public read keeps photo URLs cacheable by CDNs; listing UUIDs are not guessable, and
-- listing_media rows (RLS) decide which photos a page shows. Only someone who can manage
-- the listing may upload or remove its photos. Runs only on Supabase.
do $$
begin
  if exists (select 1 from pg_namespace where nspname = 'storage') then
    insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
    values ('listing-media', 'listing-media', true, 15728640, array['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'])
    on conflict (id) do nothing;

    execute $p$create policy listing_media_upload on storage.objects for insert to authenticated
      with check (bucket_id = 'listing-media' and (storage.foldername(name))[1] = 'listings'
                  and public.can_manage_listing(((storage.foldername(name))[2])::uuid))$p$;
    execute $p$create policy listing_media_remove on storage.objects for delete to authenticated
      using (bucket_id = 'listing-media' and (storage.foldername(name))[1] = 'listings'
             and public.can_manage_listing(((storage.foldername(name))[2])::uuid))$p$;
  end if;
end $$;
