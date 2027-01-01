# Offline deployment

Default provider is Ollama. External document and media research is denied before DNS unless DZ_STAR_WEB_RESEARCH=1. Cloud inference requires explicit DZ_STAR_PROVIDER=agnes. These application checks are not a system firewall.

On a trusted connected staging machine, obtain the reviewed Windows qualification lock and download matching wheels with pip download --require-hashes --only-binary=:all: -r requirements-windows.lock -d wheelhouse. Review the lock and transfer the wheelhouse and lock to the offline machine. Run INSTALL-OFFLINE.ps1 -Wheelhouse PATH as a non-admin user. Provision trusted Python, Ollama, model files and optional studio engines separately; the installer does not fetch them. Use a disconnected VM or host firewall denying outbound traffic while preserving loopback. Verify the lock contains no direct remote URLs before installation.

Qualification: disconnect external networking, run server.doctor, launch START-SECURE.ps1, test chat, document embeddings, missions and media engines. Inspect OS network telemetry and verify no external connection succeeds. Browser links and optional executables are not constrained by Python's network policy. No actual air-gapped qualification has yet been performed.
