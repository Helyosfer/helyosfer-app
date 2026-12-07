# Key management

Helyosfer uses a random 256-bit AES key for each installation.

## Platform protection

- **Windows:** the key is stored in the user-data directory as a DPAPI-protected
  blob bound to the current Windows user.
- **Linux:** the Python `keyring` interface uses Secret Service or KWallet when
  a suitable backend is available.
- If no OS key store is available, Helyosfer uses a local file restricted to
  mode `0600`. This fallback is not silent: Settings displays the active method
  and a warning.

When an old `encryption.key` file is found, the key is written to the OS store,
read back, and verified before the old file is removed. This avoids leaving a
second raw-key copy on disk after migration.

## Sealing the key with the app password (optional)

By default the app password only gates the window: the data key is held by
the OS store and anyone signed in to the same OS account can reach it. With
**Settings → Security → Encrypt with my password** turned on:

- the OS store holds a random *device key* instead of the data key;
- the settings file holds the data key sealed with AES-256-GCM under
  `HKDF-SHA256(device key || Argon2id(password, salt))` (`utils/key_seal.py`);
- the database is opened and checked only after sign-in, and locking the app
  forgets the data key.

Neither the settings file, the device key nor the password alone opens the
records. Changing the password re-seals the key. Turning the mode on writes the
seal before the OS store changes, and turning it off restores the data key to
the OS store before the seal is removed; the seal carries the fingerprints of
both keys, so a crash in between is recognised at the next sign-in and the
profile opens unsealed. If the device key is gone (Windows reinstalled), the
startup screen offers the recovery key, which unseals the profile.

## Recovery package

The raw key is never exported. A recovery package protects it with AES-256-GCM
using a key derived from a password of at least 12 characters through
PBKDF2-HMAC-SHA256. Store the package and password separately. A lost password
cannot be recovered.

During import, the recovered key is first checked against every AEAD field in
the database. A mismatched key never replaces the active key.

Settings → Backup → **Save recovery key** writes a package; the startup-failure
screen offers **Use a recovery key** when this device can no longer open the
records.

## Key rotation

Rotation first creates a verified backup. A temporary database copy is
decrypted with the old key, encrypted with the new key, and validated. The new
key and staged database are swapped under the same journal and key escrow as a
restore, so a crash between the two steps is rolled back at the next start.

A rotation request carries the current key fingerprint and a unique rotation
identifier. Stale or accidentally repeated requests are rejected. Any legacy
CBC fields must be migrated before rotation.

An attacker who fully controls the signed-in OS account and the running
Helyosfer process can access data despite the OS key store. This model reduces
the risk of copying a key from disk or accessing it from another OS account; it
does not solve compromise of the operating-system account itself.
