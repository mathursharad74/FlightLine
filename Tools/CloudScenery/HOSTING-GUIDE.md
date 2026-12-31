# Flightline scenery hosting bundle

No files have been uploaded and no hosting account has been configured.

Upload `chunks/` and `cloud-manifest.json.gz`, together with the credits and notices, to a static HTTPS directory. The resumable `catalog-checkpoint.jsonl` is publisher bookkeeping and need not be uploaded. Do not decompress or rename the chunk objects. Preserve exact bytes and paths; serve ZIPs without content transformation. No PHP, database, game server or inbound game-PC ports are required.

Recommended response configuration: chunk objects `Cache-Control: public, max-age=31536000, immutable`, `Content-Type: application/zip`; manifest `Content-Type: application/gzip`. Keep the origin stable and avoid cross-origin redirects. Downloads use ordinary outbound HTTPS GET. Hosting/storage/egress costs depend on your provider; this package does not purchase a service.

After upload, set `enabled` to true and `origin` to that HTTPS directory in the compact client's `cloud-settings.json`. Keep its manifest SHA-256 unchanged. Launch with `Launch-Cloud.cmd`. `Launch-Offline.cmd` never downloads and uses only the currently cached region. The original full offline installation remains available separately.

The compact client manages at most 5,000,000,000 logical bytes including its runtime, cache and transaction workspace. This hosting bundle and the retained full offline installation are separate and do not fit inside that allowance. Move the hosting bundle to your chosen server/external storage after upload if you want to reclaim development-PC space. Do not remove the offline installation unless you intentionally choose to give it up.

The sources include public-domain and openly licensed derivatives; ODbL attribution and source notices remain applicable. Read CREDITS.txt and NOTICES.txt before redistribution. This is the existing regional dataset, not nationwide USA/Canada coverage or newly acquired photogrammetry.
