# NUMIDIA AI V1 — readiness checklist

This branch is a development candidate, not a released V1.0.
Run INSTALL-SECURE.ps1 with the reviewed Windows dependency lock, install trusted Ollama separately, provision the configured models explicitly, and run START-SECURE.ps1. The dashboard is http://127.0.0.1:7891/control.
Run .venv/Scripts/python.exe -m server.doctor to inspect local resources and missing models. Password status reflects the current process environment only. The diagnostic does not download anything.

Release gates still required: actual Windows browser smoke tests, real Ollama inference and embedding tests, offline firewall qualification, reviewed dependency lock, end-to-end media tests, backup restore verification, license review, and explicit merge approval. Scheduled tasks and media engines require separate operator configuration. No automatic self-modification or VM execution is provided.

## Live local qualification
With Ollama running, all configured models installed and web research disabled, run `.venv/Scripts/python.exe -m server.qualification` from the repository. It checks each distinct configured text model with a fixed prompt and tests real local embeddings. A nonzero exit indicates failure. This does not certify network isolation, browser operation, model intelligence or production readiness. Run on the actual target machine with external network access blocked by the operator.
