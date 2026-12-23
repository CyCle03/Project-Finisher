# Finding Reference

Finding codes are stable public identifiers. Severity can evolve when confidence improves, but a
code will not be reused for a different meaning.

| Code | Default severity | Meaning | Response |
|---|---|---|---|
| ENV001 | info | No Python project detected | Scan a Python project or wait for future language support. |
| ENV002 | warning | No local virtual environment detected | Create `.venv` or verify that an external manager is intentional. |
| DEP001 | error | No supported dependency manifest | Add a supported manifest. |
| DEP002 | warning | Imported package is not declared | Verify its distribution name and declare it. |
| DEP003 | error | TOML dependency file cannot be parsed | Correct the TOML syntax. |
| DEP004 | warning | A requirement is not valid PEP 508 | Rewrite the requirement in PEP 508 form. |
| DEP005 | error | Python syntax prevents import analysis | Correct the indicated source line. |
| DEP006 | error | `package.json` cannot be parsed | Correct the JSON syntax. |
| DEP007 | info | JavaScript lock file missing | Commit the selected package manager's lock file. |
| DEP008 | warning | JavaScript import is undeclared | Declare it in the nearest owning `package.json`. |
| DEP009 | warning | JavaScript sources have no package manifest | Add one if external packages are required. |
| STR001 | warning | README missing | Add project purpose and usage documentation. |
| STR002 | warning | Installation guidance missing | Add reproducible installation commands. |
| STR003 | warning | License missing | Choose a license and add its full text. |
| STR004 | warning | `.gitignore` missing | Add a Python-aware ignore file; this is safely fixable. |
| STR005 | warning | A path could not be inspected | Correct permissions and scan again. |
| STR006 | error | `.project-finisher.toml` cannot be parsed | Correct its TOML syntax. |
| TST001 | warning | No test files detected | Add focused automated tests. |
| GIT001 | warning | Git repository/worktree not detected | Initialize Git if source control is intended. |
| GIT002 | warning | A protective ignore rule is missing | Preview and apply the safe fix or add the rule manually. |
| GIT003 | error | A potentially sensitive file is tracked | Remove it from tracking/history and rotate real credentials. |
| SEC001 | warning | Generic credential assignment suspected | Move real values to protected environment configuration. |
| SEC002 | critical | Private-key material detected | Remove it, revoke/rotate it, and audit history. |
| SEC003 | critical | Known credential token shape detected | Revoke/rotate it immediately and audit history. |
| SEC004 | warning | Embedded credential in URL detected | Remove credentials from the URL and inject them from environment variables. |

Project Finisher never includes the suspected credential value in a finding.
