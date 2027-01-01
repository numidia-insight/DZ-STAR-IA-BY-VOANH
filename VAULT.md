# NUMIDIA AI VAULT

Encrypt an existing backup with `python -m server.vault encrypt backup.zip backup.vault`.
Recover with `python -m server.vault decrypt backup.vault recovered.zip`.
Passwords are prompted interactively, not passed on the command line.
AES-256-GCM authenticates the ciphertext and header; scrypt derives the key with a random salt. Maximum plaintext size 128 MiB. Existing destinations are never overwritten. Keep the password separately; there is no recovery backdoor.

This encrypts files explicitly selected by the operator. It does not encrypt live databases, original backup ZIP files, temporary files, or other application data. Decryption creates plaintext; use a trusted encrypted disk. Existing backup coverage remains knowledge and missions only. Restoring database contents into the application is not implemented. Do not extract untrusted archives. Use BitLocker or equivalent for data at rest, and restrict local access. Test recovery before relying on backups.
