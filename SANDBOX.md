# NUMIDIA AI code qualification

The code lab generates Python proposals locally, parses syntax, flags selected sensitive imports and calls, and archives proposals by SHA-256 under STARTRECK/proposals. It never executes them. Static checks are heuristic and can miss dangerous behavior; an empty findings list is not approval.

Before executing any proposal, review its full source and dependencies. Use a disposable VM with networking disabled, no host folders, no credentials, a non-administrator account, resource limits and a clean snapshot. Do not execute generated code on the host. Review test outputs and diffs before any manually authorized repository change.

No VM provisioning, runtime isolation, automatic merge or self-modification is implemented by this module.
