# NUMIDIA AI — Windows deployment
Candidate branch only; not a production release.
1. Review the exact commit, upstream licensing and Windows qualification artifact. Obtain the reviewed requirements-windows.lock and matching offline wheelhouse from trusted staging. Verify hashes and ensure the lock contains no direct remote URLs.
2. Install trusted Python 3.12 and Ollama separately. Provision licensed, verified model files, including bge-m3. Keep Ollama bound to loopback. Do not expose port 11434 to the LAN.
3. Run DEPLOY-CHECK.ps1 as a standard user. Install with INSTALL-OFFLINE.ps1 -Wheelhouse PATH in a clean checkout. Use an isolated machine or enforce outbound network denial with loopback preserved.
4. Run START-NUMIDIA-LOCAL.ps1. Optional arguments GeneralModel, ReasoningModel, WritingModel, ReviewModel and CodingModel select installed models. Default qwen3:8b for all roles. The launcher forces local provider and disables application web research for this process only.
5. Open http://127.0.0.1:7891/control manually; user admin, password chosen at startup. Run a real chat, document embedding, mission, export, backup and recovery test.
6. Keep active SQLite databases on a local encrypted disk. NAS may hold encrypted backup archives only after verification; do not move live databases onto SMB. No NAS credentials or mounts are configured by these scripts.
7. Test with network disconnected and inspect outbound connections. Record actual inference performance, browser compatibility, model digests and recovery results before release.
The scripts do not install Ollama, download models, change firewall rules, bypass execution policy, create Windows services or shortcuts, or configure a NAS. The preflight does not certify hardware suitability or network isolation.
