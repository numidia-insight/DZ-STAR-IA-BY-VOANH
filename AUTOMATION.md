# NUMIDIA AI Automation

Run from the project directory using the qualified virtual environment.

- Register: `.venv/Scripts/python.exe -m server.scheduler add "Prepare a local report" daily`
- List: `.venv/Scripts/python.exe -m server.scheduler list`
- Run one due job: `.venv/Scripts/python.exe -m server.scheduler tick`
- Disable: `.venv/Scripts/python.exe -m server.scheduler disable ID`

Cadences are elapsed UTC intervals: daily, weekly, every30days (not calendar months). First execution is due after one interval. No catch-up burst. Use Windows Task Scheduler to invoke tick periodically only after testing; no task is installed automatically. Avoid running tick concurrently with interactive inference; the scheduler lock covers scheduled jobs only. After a hard crash, confirm no scheduler is running before invoking recover. Interrupted mission checkpoints can be resumed from the control dashboard. Jobs and outputs are local plaintext; protect the account and disk. No internet research or external actions are performed by this text-only scheduler.
