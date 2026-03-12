# Urmei

## Guidelines

### Practices

- Keep custom apps modular and isolated from ERPNext/Frappe core.
- Organize code into proper folders: doctype, page, report, dashboard_chart, etc.
- Avoid modifying core files; use hooks, fixtures, and patches instead.
- Use Python 3 and follow PEP-8.
- Use 4-space indentation, not tabs.
- Use CamelCase for class names, snake_case for variables and functions.
- Use meaningful and descriptive names.
- Use Custom Fields or Property Setters when changing standard doctypes.
- Follow consistent naming: posting_date, status, company.
- Choose proper field types: Link, Select, Table, Currency, etc.
- Include docstrings for all classes and functions.
- Avoid hardcoding values — fetch from `frappe.conf` or constants.
- Use proper type extention classes while extending core
- The code bussiness logic should not be in whitelisted methods , the bl should be in seperate service class and should be callable with a generic output instead of a single api response structure.
- logging should follow the `logger = get_logger("file_name")` struture and try to avoid additional files unless neccessary
- Logically related code should be group and not distributed across the code (example third party api call should be a util which can be commonly accesed and config files loaded from a single location)
- Use proper type signatures
- Use `allow_guest=True` only if public access is intended.
- Add translation wrappers to all the messages
- Monkeypatches are discouraged
- Do not directly use `frappe.db.commit()` in between a transaction , as the transaction is managed by frappe. This can be ignored in rare cases for example when implemeting transaction locks, but careful attention is required
- Use ORM instead so that hooks are triggered consistently
- Avoid `SELECT *;` use specific columns.
- use `frappe.throw()` instead of using `raise`
- Use proper hooks based on the locical aspect - example a document alter should not be implemented in a validate hook.
- Keep direct references in entiy relationships where it make sense. For example , an Delivery Partner should be directly linked with his User instead of linking it via Devivery Partner -> Contact -> User
- Use `logger.xx()` instead of `print()` for logs.

#### Client side scripting

> Custom UI's are encoraged over modifying frappe UI , but if the scripting is required following need to be enforced

- Use `frappe.ui.form.on("Doctype", { ... })` pattern.
- Use `frappe.call()` with error handling.
- Avoid direct DOM access; use frm methods.
- Break code into reusable functions.

#### Configuration Changes

- The role permissions, site config changes and other configuratioin changes done from UI needs to be recorded in `releases/<vx.x.x>-<JIRA-ID>.md` file.

#### Performance Tips

- Avoid DB queries in loops.
- Use Redis cache: frappe.cache().
- Index commonly queried fields.
- Use background jobs (frappe.enqueue) for long operations.

## Branching Strategy

```plaintext
main -> production
develop -> staging
feat/_ -> feature work
fix/_ -> normal fix work
refactor/_ -> refactor work
hotfix/_ -> productioin hotfixes
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/urmei
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.

### License

mit
