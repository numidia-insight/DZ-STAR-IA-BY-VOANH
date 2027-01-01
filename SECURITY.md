# Security policy

This branch is experimental. Do not deploy before review and passing tests.

## Windows local installation
Use a dedicated non-admin account or isolated VM. Install Python 3.12 and FFmpeg from verified sources. Create a virtual environment and review dependency versions before installing requirements.txt. Run pip-audit and unittest discover -s tests -v before launch.
Set DZ_STAR_PASSWORD to a unique random password of at least 16 characters in the launching process environment. Run STARSHIP.bat and visit http://127.0.0.1:7891. Authenticate as admin. Enter dedicated Agnes keys only for the session. Do not reuse production credentials.
Never expose the service to a LAN or internet. Do not commit credentials. Revoke any previously exposed keys and remove old plaintext key files after checking other applications do not need them.

## Remaining risks
DNS validation before HTTP connection does not prevent DNS rebinding; enforce outbound network policy blocking private and special-use ranges at the VM or network boundary. Dependencies are not yet locked with hashes. Prompt injection mitigations are not a guarantee. The request budget resets on restart and is not a monetary limit. Verify provider data retention and code licensing before production use.
Report vulnerabilities privately to the repository owner.
