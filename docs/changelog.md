# Changelog

All notable changes to Django Admin MCP are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.12.1] - 2026-12-30

Security release: inline operations now follow the child model's own access rules. Upgrade if you expose a parent model whose inline rows are restricted by a `get_queryset()` or by the child's `ModelAdmin` permissions.

### Security
- **Inline writes can no longer reach rows the token may not touch.** `inlines` in `create_*` and `update_*` checked only the inline's own permissions, so a token allowed to change the parent could add, change or delete child rows that the inline's `get_queryset()`, the child `ModelAdmin`'s `get_queryset()`, or its `has_add/change/delete_permission()` denied it. Rows outside either queryset are now `not_found`, and model-level, object-level and delete-cascade checks of the child's admin apply as they do in the child's own tools. Reported by Ugur Celik ([@ucsurf](https://github.com/ucsurf)).
- **`include_inlines` honors the inline's `get_queryset()`**, and the child's admin applies even when it is registered only with the default admin site and not exposed to MCP.

### Changed
- If the child model has a `ModelAdmin` that denies add, change or delete, inline operations of that kind are refused even where the inline itself allows them. Grant the permission on the child's `ModelAdmin` to allow them.

## [0.12.0] - 2026-11-24

Models and the server can now describe themselves to MCP clients, and custom field types from packages like django-markitup and django-polymorphic work end to end.

### Added
- **`mcp_description` describes a model's business role.** Set it on a `ModelAdmin` and the text is prepended to every tool description for that model and returned as `description` by `describe_<model>`, the `models://` schema resource and `find_models`, so clients know what a model is for and the rules around it, not just its fields.
- **`MCP_INSTRUCTIONS` sets the server instructions.** Its value is returned as `instructions` in the `initialize` result, which MCP clients pass to the model as guidance for using the server. The field is omitted when the setting is unset or empty. ([#134](https://github.com/7tg/django-admin-mcp/pull/134), thanks @iddqd1)

### Fixed
- `get_*` and `list_*` serialize custom field values (such as django-markitup's `Markup`) through the field's `value_to_string()` instead of failing JSON serialization, and a partial `update_*` no longer overwrites an omitted custom-valued field with its `str()`. `describe_*` names a wrapped `on_delete` (django-polymorphic's `PolymorphicGuard`), and `get_*` with `include_inlines` finds inline rows whose foreign key points at a multi-table parent model. ([#132](https://github.com/7tg/django-admin-mcp/pull/132), thanks @Iv)

## [0.11.1] - 2026-10-20

Admin history shows changes to `author`-like fields again.

### Fixed
- Admin history no longer redacts fields such as `author`, `authority` or `authored_at`. The audit-log redactor matched `auth` as a substring, so any change to an `author` foreign key was logged as `***REDACTED***`. Keys that contain `auth` anywhere else (`auth_token`, `basic_auth`, `authorization`, `authorize_url`, ...) are still redacted. ([#127](https://github.com/7tg/django-admin-mcp/pull/127), thanks @vishalhabib99)

## [0.11.0] - 2026-10-16

The endpoint can now run over stdio, and tool failures are reported the way the MCP spec describes.

### Added
- **`mcp_stdio` management command serves the endpoint over stdio.** Clients that can only launch a local process, and registries that boot a server to inspect its tools, run `python manage.py mcp_stdio --token mcp_<key>.<secret>` (or set `DJANGO_ADMIN_MCP_TOKEN`). Each newline-delimited JSON-RPC message goes through the same code path as `POST /mcp/`, so authentication, permission capping and audit logging are unchanged. Notifications get no reply; diagnostics go to stderr.
- A `Dockerfile` that serves the bundled example project, with a `seed_mcp_token` command that creates a token with a known value and sample data, so the server can be started without a host project.

### Fixed
- **Tool failures now set `isError: true` on the `tools/call` result**, as the MCP spec describes, so clients stop treating "not found", validation and permission errors as successes. The JSON text in `content` is unchanged. A tool name that resolves to nothing (unknown operation, unregistered or unexposed model, no `operation_model` shape) is now a JSON-RPC `-32602` error naming the tool, instead of a result reading `Unknown operation: no` ([#126](https://github.com/7tg/django-admin-mcp/issues/126))

### Removed
- The example project's `run_mcp_server` command, which imported a function the package no longer exports.

## [0.10.1] - 2026-10-09

No code changes. This release updates what the package says about itself.

### Added
- Django 5.1, 5.2 and 6.0 and Python 3.13 and 3.14 are tested in CI and declared in the package classifiers. The suite passed on them unchanged.
- A demo film in the README and on the docs landing page, rendered from `docs/media/render_demo.py`.
- A security policy with private vulnerability reporting, issue templates, and Dependabot for Actions and the uv lock.

### Changed
- Dev tooling updated (ruff 0.16, mypy 2.4, django-stubs 6). The ruff formatter is kept out of Markdown code blocks.

## [0.10.0] - 2026-10-05

This release closes the gaps found by driving every tool against a realistic admin. Several response and validation contracts change; read **Changed** before upgrading.

### Fixed
- **`update_*` no longer wipes or rejects `DateTimeField` values.** The update path fed `model_to_dict()` output to the admin form as if it were POST data, which the admin's split date/time widget does not read: any update silently set optional `DateTimeField`s to `None`, and models with a required one (including the stock `UserAdmin`, via `date_joined`) could not be updated at all. Updates, bulk updates, and inline updates now change only the fields the caller sent ([#114](https://github.com/7tg/django-admin-mcp/issues/114))
- Updates no longer fail with a data integrity error when a `JSONField` holds `{}` or `[]` ([#114](https://github.com/7tg/django-admin-mcp/issues/114))
- `DateTimeField`s accept a single ISO 8601 string on create and update; previously only the widget's `<field>_0`/`<field>_1` keys worked, and only on create ([#114](https://github.com/7tg/django-admin-mcp/issues/114))
- `create_*` and `bulk_*` create apply model defaults to omitted fields instead of reporting them as required, and fill omitted `prepopulated_fields` targets by slugifying their source fields ([#115](https://github.com/7tg/django-admin-mcp/issues/115))
- `save_related()` and `save_formset()` overrides now run: create, update, and bulk go through the admin's `save_form` → `save_model` → `save_related` pipeline, with inline rows saved through the admin's own formsets ([#118](https://github.com/7tg/django-admin-mcp/issues/118))
- Read-only checks use `get_readonly_fields(request, obj)` rather than the bare `readonly_fields` attribute ([#118](https://github.com/7tg/django-admin-mcp/issues/118))
- `actions_*` interpolates action descriptions (`"Delete selected articles"` instead of `"Delete selected %(verbose_name_plural)s"`) ([#119](https://github.com/7tg/django-admin-mcp/issues/119))

### Added
- **File uploads.** A `FileField`/`ImageField` value can be sent as `{"filename": ..., "content_base64": ..., "content_type": ...}` on create, update, bulk, and inline rows; `null` clears an optional file. The decoded size is capped by the new `MCP_UPLOAD_MAX_FILE_BYTES` setting (default 5 MiB), and the admin history records only the filename and size. Django's `DATA_UPLOAD_MAX_MEMORY_SIZE` still bounds the request body, so raise it to accept files above roughly 1.8 MB ([#120](https://github.com/7tg/django-admin-mcp/issues/120))
- **`list_*` filters reproduce the admin changelist.** New lookups (`iexact`, `startswith`/`endswith` variants, `range`, `date`, `year`, `month`, `day`); relation paths declared in the admin's `list_filter` or `date_hierarchy` (for example `customer__is_staff`); and `SimpleListFilter` subclasses addressed by their `parameter_name`. `describe_*` lists the usable filters and their choices under `admin_config.filters`. Undeclared relation paths and hidden fields stay unfilterable ([#116](https://github.com/7tg/django-admin-mcp/issues/116))
- **Computed admin values are returned under `_computed`.** `get_*` evaluates the non-field entries of `readonly_fields`, and `list_*` those of `list_display`, the way the admin does ([#117](https://github.com/7tg/django-admin-mcp/issues/117))
- `create_*` accepts `inlines`, with the same shape as `update_*` ([#118](https://github.com/7tg/django-admin-mcp/issues/118))
- `message_user()` output is returned as a `messages` list of `{level, message}` on `action_*`, `bulk_*`, and successful create/update/delete. Set `mcp_return_messages = False` on a ModelAdmin to suppress it; `MCPTokenAdmin` does, so a new token's plaintext is never returned over MCP ([#119](https://github.com/7tg/django-admin-mcp/issues/119))

### Changed
- **Non-editable fields are now serialized.** `auto_now`/`auto_now_add` timestamps, `editable=False` fields and the like appear in every serialized row, under the existing `mcp_fields`/`mcp_exclude_fields` rules. Review admins whose non-editable fields or computed `list_display`/`readonly_fields` methods expose data you do not want served, and add them to `mcp_exclude_fields`; a computed method that derives its value from a hidden field cannot be detected automatically ([#117](https://github.com/7tg/django-admin-mcp/issues/117))
- **Parent and inline writes are atomic.** Any inline validation, permission, or `min_num`/`max_num` error now rolls back the whole call and returns an error with `"code": "inline_error"` and the per-row details under `inlines.errors`. Previously the valid rows were saved and the response still said `success: true` ([#118](https://github.com/7tg/django-admin-mcp/issues/118))
- **Input the form would ignore is rejected.** Unknown, read-only, non-editable, and form-excluded keys return `Invalid field` / `Cannot set readonly fields` on create, update, and bulk instead of being dropped; malformed inline operations (unknown inline name, `_delete` without `id`, a duplicated row id, stray keys) are errors too ([#118](https://github.com/7tg/django-admin-mcp/issues/118))
- `list_*` validates filter values: `in` needs a list, `range` a two-item list, `isnull` a boolean ([#116](https://github.com/7tg/django-admin-mcp/issues/116))
- `tools/list` offers write tools only to tokens holding the matching permission: `create_*` needs add, `update_*` and `action_*` change, `delete_*` delete, and `bulk_*` any of the three ([#119](https://github.com/7tg/django-admin-mcp/issues/119))
- `update_*` accepts `<field>_id` foreign-key aliases, as `create_*` already did ([#118](https://github.com/7tg/django-admin-mcp/issues/118))

## [0.9.0] - 2026-10-04

### Security
- **Related models without an MCP admin are no longer served unchecked.** `related_*` and `get_*` with `include_related` previously returned every field of a related model that was not registered through `MCPAdminMixin` (for example the `User` behind a foreign key, password hash included) to any token that could view the parent. Related models now answer to their admin's view permission, queryset scope, and `fields`/`exclude` — the MCP admin, or the default admin site's registration — and models with no admin at all are not served
- **Inline rows require view permission on the inline.** `include_inlines` now calls the inline's own `has_view_permission` (as the admin change page does) and serializes rows under the inline's `fields`/`exclude`
- **Object-level permissions are enforced.** `get_*`, `update_*`, `delete_*`, `bulk_*`, `related_*`, `history_*`, and `delete_selected` now call `has_view/change/delete_permission(request, obj)` with the target row, so admins that restrict access per object are honored
- **Deletes no longer cascade past the caller's permissions.** `delete_*`, `bulk_*` delete, and `delete_selected` run the admin's `get_deleted_objects()` check and refuse when the cascade reaches related objects the token may not delete, or protected objects
- **Hidden fields cannot be probed.** `list_*` `filters` and `order_by` accept only MCP-visible fields (plus the primary key) and no reverse relations; `autocomplete_*` no longer falls back to searching hidden fields; `related_*` no longer serves a hidden forward relation; and values written to hidden fields are redacted from the admin history that `history_*` returns
- **Non-superusers manage only their own MCP tokens.** In `MCPTokenAdmin` (and therefore over MCP), a non-superuser sees, edits, and regenerates only tokens linked to their own user and can link a token only to themselves; previously MCPToken add/change permission was enough to mint or take over a token carrying another user's — including a superuser's — authority
- `confirmation_data` can no longer override the `action`, `index`, `select_across`, or `_selected_action` fields of an admin action request
- Inline `fields`/`exclude`/`readonly_fields` now also apply to inlines that declare a custom `form`

## [0.8.1] - 2026-09-29

### Added
- **Choice fields serialize with a `<field>_display` label sidecar.** Every field defined with `choices` (`IntegerChoices`, `TextChoices`, plain or grouped lists) keeps its raw stored value and gains a `<field>_display` key carrying the human-readable label (`"status": 2, "status_display": "Active"`), so MCP clients no longer need a schema round-trip to interpret enum values. Sidecars honor `mcp_fields`/`mcp_exclude_fields` visibility and never shadow a real model field of the same name ([#113](https://github.com/7tg/django-admin-mcp/issues/113))

### Fixed
- `describe_*` now flattens grouped (optgroup) choices into individual value/label pairs; previously each group serialized as a single broken entry with the stringified inner list as its label ([#113](https://github.com/7tg/django-admin-mcp/issues/113))

## [0.8.0] - 2026-09-17

### Added
- **`MCP_ALLOW_URL_TOKEN` accepts the bearer token as a URL path segment.** Web MCP clients (claude.ai and ChatGPT custom connectors) register a plain URL and authenticate over OAuth, with no field for a static `Authorization` header, leaving them unable to reach the header route at all. With the setting enabled, `POST <mount_point>/mcp_<key>.<secret>/` authenticates the same token through the same pipeline; the route returns `404` while the setting is false (the default), and the header route is unaffected either way. The URL is now the credential — it reaches access logs and browser history — so use a dedicated, narrowly-scoped token for it

## [0.7.2] - 2026-09-16

### Changed
- **`list_*` rejects invalid `filters` and `order_by` instead of silently dropping them.** Unknown fields, disallowed lookups, and relation traversal now return an error response naming every offending key; previously the query ran without those filters, handing the caller a success-shaped but unfiltered result ([#111](https://github.com/7tg/django-admin-mcp/issues/111))

## [0.7.1] - 2026-09-16

### Fixed
- `describe_*` (and any handler response) no longer crashes with `PydanticSerializationError` when admin config or model metadata contains Django lazy translation proxies — `gettext_lazy` fieldset names, `verbose_name`s, and the like now serialize as their string value

### Changed
- Minimum Pydantic version is now 2.7 (the log-redaction path already relied on a 2.7 feature; the floor now reflects reality)

## [0.7.0] - 2026-09-15

### Security
- **`tools/list` is filtered by the requesting token's permissions.** Models failing the `has_module_permission` / view permission checks are skipped, mirroring `find_models` and `resources/list`; a minimally-privileged token can no longer enumerate every exposed model's tool schemas ([#101](https://github.com/7tg/django-admin-mcp/issues/101))
- **Fields hidden by `mcp_fields`/`mcp_exclude_fields` disappear from every schema surface.** Tool descriptions, `describe_*`, and the `models://{model}/schema` resource previously listed the name, type, and constraints of deliberately hidden fields (password/token/PII columns); they now apply the same include/exclude resolution as serialization. Reverse relations stay discoverable for `related_*` under an include list ([#102](https://github.com/7tg/django-admin-mcp/issues/102))
- **Bulk update redacts sensitive values in `LogEntry` messages.** `bulk_<model>` with `operation: "update"` wrote plaintext secrets into `django_admin_log` while the single-update path redacted them; both now share the same redacting serializer (which also drops the stray quote the old truncation branch appended) ([#104](https://github.com/7tg/django-admin-mcp/issues/104))
- **Inline writes honor the inline admin's `fields`, `exclude`, and `readonly_fields`.** The inline form is now resolved through the inline's `get_formset()` like the Django admin, and keys targeting readonly or undeclared fields are rejected with the same error shapes as top-level update instead of being silently written ([#105](https://github.com/7tg/django-admin-mcp/issues/105))
- **`MCPToken.has_perm`/`has_perms`/`has_module_perms` are capped by the linked user's permissions.** These public methods answered from the token's raw grants, bypassing the 0.5.0 cap rule that MCP requests already enforce; they now answer from `get_effective_permissions()`, matching the `TokenUser` proxy. `get_all_permissions()` remains raw-grant introspection and is documented as such ([#109](https://github.com/7tg/django-admin-mcp/issues/109))

### Fixed
- Admin hooks calling `self.message_user()` in `save_model`/`delete_model`/actions no longer crash MCP writes with `MessageFailure`: the synthetic MCP requests now carry an in-memory messages storage. This also un-breaks the `create_mcptoken` tool, which could never succeed ([#100](https://github.com/7tg/django-admin-mcp/issues/100))
- `search_fields` operator prefixes (`^`, `=`, `@`) and `field__lookup` forms no longer break `list_*` search and `autocomplete_*`: searching goes through `ModelAdmin.get_search_results()`, so custom overrides are honored too ([#103](https://github.com/7tg/django-admin-mcp/issues/103))
- `related_*` on a null forward FK/O2O returns `{type: "single", result: null}` instead of the undocumented `value` branch stringifying `None`, and an empty reverse one-to-one returns the same null result instead of "An internal error occurred" ([#106](https://github.com/7tg/django-admin-mcp/issues/106))
- Grouped (tupled) entries in the admin's `fields` — e.g. `fields = [("name", "email")]` — no longer make `get_*`/`list_*` return empty objects; include/exclude lists are flattened before use ([#107](https://github.com/7tg/django-admin-mcp/issues/107))
- Input-validation gaps: a legitimate `pk=0` is looked up instead of rejected as missing; `bulk_*` with a non-list `items` returns `{"error": "items must be a list"}` instead of a success-shaped no-op; `history_*` honors the `offset` it accepts ([#110](https://github.com/7tg/django-admin-mcp/issues/110))

### Changed
- JSON-RPC notifications never receive a response body: the whole `notifications/` namespace (e.g. `notifications/cancelled`, `notifications/roots/list_changed`) and any request without an `id` return an empty HTTP 202, per JSON-RPC 2.0. Unknown request methods with an `id` keep the `-32601` error envelope ([#108](https://github.com/7tg/django-admin-mcp/issues/108))

## [0.6.0] - 2026-09-15

### Security
- **All row lookups now honor `ModelAdmin.get_queryset()` scoping.** `update_*`, `delete_*`, `bulk_*`, `related_*`, `history_*`, and `autocomplete_*` previously used `model.objects` directly, so rows hidden from the admin changelist (multi-tenant filters, soft-delete, proxy scoping) could still be read, updated, or deleted by pk ([#88](https://github.com/7tg/django-admin-mcp/issues/88))
- **`mcp_expose = False` models are no longer callable.** Tools for non-exposed models were hidden from `tools/list` but executed when called by name; they now return the same "Model not found" error as unregistered models ([#89](https://github.com/7tg/django-admin-mcp/issues/89))
- **`related_*` only serves actual relations.** Any attribute name (plain fields, properties, methods) was previously returned as a string value, bypassing `mcp_fields`/`mcp_exclude_fields`; non-relation names are now rejected ([#90](https://github.com/7tg/django-admin-mcp/issues/90))
- **Related and inline reads check permissions on the related model.** `related_*` returns `permission_denied` and `include_related`/`include_inlines` omit models the token may not view; related rows also come from the related admin's queryset scope ([#91](https://github.com/7tg/django-admin-mcp/issues/91))
- **Inline updates and deletes are scoped to the parent object.** Inline items in `update_*` were looked up by pk alone, allowing any row of the inline model to be modified or deleted through an unrelated parent ([#92](https://github.com/7tg/django-admin-mcp/issues/92))
- **Admin token regeneration requires POST and change permission.** The regenerate view previously invalidated and reissued credentials on a plain GET (CSRF-able) and admitted any active staff user regardless of MCPToken permissions ([#96](https://github.com/7tg/django-admin-mcp/issues/96))

### Fixed
- `get_*` with `include_related: true` no longer fails with "An internal error occurred" on models that have a forward ForeignKey ([#93](https://github.com/7tg/django-admin-mcp/issues/93))
- Negative or non-integer `limit`/`offset` in `related_*`, `history_*`, and `autocomplete_*` now return a JSON validation error instead of an unhandled HTTP 500; these handlers also honor the `MCP_MAX_LIST_LIMIT` cap, and `call_tool` gained a last-resort sanitized-error guard ([#94](https://github.com/7tg/django-admin-mcp/issues/94))
- Bulk and action paths follow the standard admin pipeline: `delete_selected` writes `LogEntry` records and calls `delete_queryset()`; bulk create/update go through `save_model()` and apply the same unknown-field/readonly guards as single-object update; bulk delete calls `delete_model()` ([#95](https://github.com/7tg/django-admin-mcp/issues/95))
- A cross-app model name collision in the MCP registry is now logged instead of silently dropping the second model's registration ([#99](https://github.com/7tg/django-admin-mcp/issues/99))

### Changed
- The JSON-RPC endpoint returns spec-compliant error envelopes: parse errors (`-32700`), unknown methods (`-32601`), and invalid params (`-32602`, sanitized details in `error.data`) come back with HTTP 200 instead of bare 400 bodies; tool-result failures return their envelope with 200 instead of 500; `notifications/initialized` returns an empty HTTP 202 ([#97](https://github.com/7tg/django-admin-mcp/issues/97))
- `MCPToken.last_used_at` writes are throttled to once per `MCP_LAST_USED_RESOLUTION` seconds (default 60; set 0 to record every use) instead of every authenticated request ([#98](https://github.com/7tg/django-admin-mcp/issues/98))

## [0.5.0] - 2026-09-15

### Changed — BREAKING
- **Token-level permissions are now enforced.** Authorization answers from the token's effective permissions — its own `permissions` and `groups` fields intersected with the linked user's Django permissions — via a permission proxy placed on `request.user`. A token can narrow its user's access but never exceed it: a token with no grants has no access even when bound to a superuser, a grant the linked user lacks stays ineffective, and deactivating the linked user disables the token's access. The linked user remains the audit identity for `LogEntry` records. **Upgrade note:** existing tokens had access equal to their user's permissions; after upgrading they must also be granted the needed permissions/groups on the token itself, or their requests will be denied.
- Leaving **Expires At** blank in the admin form now creates a token that never expires, matching the field's help text. Programmatic creation without an `expires_at` kwarg still defaults to 90 days.

### Added
- `MCPToken.get_effective_permissions()` — the token's grants capped by the linked user's permissions (what requests actually authorize with)
- `MCPToken.has_module_perms(app_label)` — module-level permission check mirroring Django's `User.has_module_perms`, used by `find_models` discovery
- `TokenUser` permission proxy (`django_admin_mcp.models.TokenUser`) answering Django's permission API from the token's effective permissions while delegating identity attributes to the linked user

### Fixed
- `find_models` now reports `tools_exposed` based on each admin's `mcp_expose` flag instead of always `true`
- The advertised `autocomplete_*` limit default now matches the handler default (10, was 20 in the schema)
- The generated `list_*` tool description now advertises the full filter-lookup whitelist (`contains`, `gt`, and `lt` were missing)

### Documentation
- Documentation audited against the code: corrected request/response shapes (JSON-RPC envelope, `params`-nested `tools/call`), error payloads, permission semantics (checks run against the token's linked user), serialization details, and settings reference (`MCP_MAX_LIST_LIMIT`, `MCP_ACTION_MAX_FILE_BYTES`); documented the action confirmation flow, file downloads, inline editing, and queryset scoping

## [0.4.0] - 2026-09-15

### Added
- **MCP Prompts** support: `prompts/list` and `prompts/get` serve workflow guides (`explore_models`, `understand_model`, `crud_guide`, `bulk_operations_guide`) ([#65](https://github.com/7tg/django-admin-mcp/issues/65))
- **MCP Resources** support: `resources/list`, `resources/templates/list`, and `resources/read` expose model schemas (`models://<model>/schema`) and instance data (`data://<model>/`, `data://<model>/<id>`), permission-filtered ([#66](https://github.com/7tg/django-admin-mcp/issues/66))
- Two-step **confirmation workflow for admin actions**: actions returning an HTML page report `requires_confirmation: true`; re-calling with `confirm: true` (plus optional `confirmation_data`) executes them. Actions also receive Django's standard POST fields (`action`, `_selected_action`) ([#63](https://github.com/7tg/django-admin-mcp/issues/63))
- `min_num`/`max_num` inline constraints are enforced when editing inlines via `update_<model>` ([#61](https://github.com/7tg/django-admin-mcp/issues/61), [#62](https://github.com/7tg/django-admin-mcp/issues/62))

### Changed
- `find_models` respects `ModelAdmin.has_module_permission()`: hidden modules are excluded from discovery ([#64](https://github.com/7tg/django-admin-mcp/issues/64))
- `list_<model>` validates `limit`/`offset` and caps page size at `MCP_MAX_LIST_LIMIT` (default 1000) ([#47](https://github.com/7tg/django-admin-mcp/issues/47))
- The two HTTP view code paths now share one auth/parse/validate/execute pipeline ([#43](https://github.com/7tg/django-admin-mcp/issues/43))

## [0.3.3] - 2026-09-15

### Added
- `mcp_use_admin_queryset` option (default `True`): list/get and admin actions now start from `ModelAdmin.get_queryset(request)`, so proxy models, soft-delete, and multi-tenant scoping match the admin changelist ([#84](https://github.com/7tg/django-admin-mcp/pull/84), [#85](https://github.com/7tg/django-admin-mcp/pull/85))
- Admin action `HttpResponse` / `StreamingHttpResponse` downloads are returned as structured file payloads (UTF-8 or base64) instead of `str(response)`, with a size cap via `MCP_ACTION_MAX_FILE_BYTES` (default 5 MiB) ([#86](https://github.com/7tg/django-admin-mcp/pull/86))
- MCP Inspector troubleshooting guide for Bearer token setup ([#81](https://github.com/7tg/django-admin-mcp/issues/81))

### Fixed
- `FileField`/`ImageField` values serialize as storage-path strings; empty image fields no longer crash `list_*` responses ([#87](https://github.com/7tg/django-admin-mcp/pull/87))
- `describe_*` no longer crashes when `ModelAdmin.ordering` is `None` (the Django default); filter classes and callables in admin config serialize as dotted paths ([#83](https://github.com/7tg/django-admin-mcp/pull/83))
- The MCP `initialize` response now reports the real package version instead of a hardcoded one

### Security
- Filter lookups are restricted to a whitelist (`exact`, `contains`, `icontains`, `gt`, `gte`, `lt`, `lte`, `in`, `isnull`) on direct fields only — relation traversal and regex lookups are rejected ([#40](https://github.com/7tg/django-admin-mcp/issues/40))
- Sensitive values (passwords, tokens, secrets) are redacted from admin `LogEntry` audit messages ([#42](https://github.com/7tg/django-admin-mcp/issues/42))
- `mcp_exclude_fields` is now applied on list and related serialization, not just get/create/update ([#82](https://github.com/7tg/django-admin-mcp/pull/82))
- `delete_selected` checks delete permission before any ID lookup to avoid leaking row existence ([#85](https://github.com/7tg/django-admin-mcp/pull/85))

## [0.3.2] - 2026-07-09

### Changed
- License changed from GPL-3.0 to MIT

## [0.3.1] - 2026-03-12

### Changed
- CRUD handlers use `ModelAdmin.save_model()` and `delete_model()` for the standard Django admin pipeline ([#74](https://github.com/7tg/django-admin-mcp/pull/74))

### Fixed
- M2M fields serialize as lists of PKs in list/get responses ([#77](https://github.com/7tg/django-admin-mcp/pull/77))

## [0.3.0] - 2026-02-08

### Added
- `non_atomic_requests` decorator to async views for `ATOMIC_REQUESTS` compatibility ([#72](https://github.com/7tg/django-admin-mcp/issues/72))
- `require_registered_model` and `require_permission` decorators for handler authorization
- Comprehensive MkDocs Material documentation with getting started guides, tool reference, and example conversations

### Changed
- Use Django's `get_actions()` to resolve admin actions for listing and execution ([#73](https://github.com/7tg/django-admin-mcp/issues/73))
- Replace `json` module with Pydantic `TypeAdapter` across all handlers ([#53](https://github.com/7tg/django-admin-mcp/issues/53), [#54](https://github.com/7tg/django-admin-mcp/issues/54), [#55](https://github.com/7tg/django-admin-mcp/issues/55), [#56](https://github.com/7tg/django-admin-mcp/issues/56))
- Wrap CRUD and bulk operations in `transaction.atomic()` for data integrity ([#57](https://github.com/7tg/django-admin-mcp/issues/57))
- Apply `require_registered_model` and `require_permission` decorators to CRUD, relations, and meta handlers
- Narrow broad exception handling in `authenticate_token`

### Fixed
- URL path duplication when mounting at custom path (e.g., `path("mcp/", ...)` produced `/mcp/mcp/`) ([#68](https://github.com/7tg/django-admin-mcp/issues/68), [#71](https://github.com/7tg/django-admin-mcp/issues/71))

### Security
- Sanitize error responses to prevent internal detail leakage ([#70](https://github.com/7tg/django-admin-mcp/issues/70))
- Add permission checks to `handle_history()`, `handle_related()`, `handle_autocomplete()`, `handle_describe()`, and `handle_find_models()`
- Inline permission checks to prevent privilege escalation
- Add field filtering to `serialize_instance()` to prevent sensitive data exposure ([#58](https://github.com/7tg/django-admin-mcp/issues/58))

## [0.2.1] - 2025

### Changed
- Restrict model lookups to MCPAdminMixin registry only
- Remove redundant `str()` calls in `_get_action_info`

## [0.2.0] - 2025

### Added
- Hashed token authentication with `mcp_<key>.<secret>` format
- O(1) token lookup via indexed `token_key` field
- Constant-time secret comparison to prevent timing attacks
- `require_registered_model` and `require_permission` decorators
- Bulk create support (`handle_bulk_create`)
- `mcp_fields` and `mcp_exclude_fields` for field filtering

### Changed
- Split `handle_bulk` into `handle_bulk_create`, `handle_bulk_update`, `handle_bulk_delete`
- Extracted permission decorators to `handlers/decorators.py`

### Security
- Token secret is now hashed with per-token salt (SHA-256)
- Token format changed to `mcp_<key>.<secret>` for structured authentication

## [0.1.0] - 2024-01-15

### Added
- Initial release
- `MCPAdminMixin` for exposing Django admin models
- Token-based authentication with `MCPToken` model
- CRUD operations: `list_*`, `get_*`, `create_*`, `update_*`, `delete_*`
- Model introspection: `describe_*`, `find_models`
- Admin actions: `actions_*`, `action_*`, `bulk_*`
- Relationships: `related_*`, `history_*`, `autocomplete_*`
- Full Django admin permission integration
- Support for Django 3.2, 4.0, 4.1, 4.2, 5.0
- Support for Python 3.10, 3.11, 3.12

### Security
- Bearer token authentication
- Token expiration (default 90 days)
- Django permission checking on all operations
- Principle of least privilege (tokens start with no permissions)

---

## Version History

| Version | Python | Django |
|---------|--------|--------|
| 0.7.2 | 3.10+ | 3.2+ |
| 0.7.1 | 3.10+ | 3.2+ |
| 0.7.0 | 3.10+ | 3.2+ |
| 0.6.0 | 3.10+ | 3.2+ |
| 0.5.0 | 3.10+ | 3.2+ |
| 0.4.0 | 3.10+ | 3.2+ |
| 0.3.x | 3.10+ | 3.2+ |
| 0.2.x | 3.10+ | 3.2+ |
| 0.1.0 | 3.10+ | 3.2+ |

---

## Upgrade Guide

### From 0.6.x to 0.7.0

No migrations. Behavior changes to review:

- **`tools/list` is now permission-filtered.** Tools appear only for models the token holds view (and module) permission on, matching `find_models`. Clients that enumerated all tools with a low-privilege token will see a shorter list; grant view permissions for models that should stay discoverable.
- **Hidden fields left every schema surface.** Fields excluded via `mcp_fields`/`mcp_exclude_fields` no longer appear in tool descriptions, `describe_*`, or `models://{model}/schema`. Clients introspecting those fields' metadata must expose them deliberately.
- **`MCPToken.has_perm`/`has_perms`/`has_module_perms` now answer from effective permissions** (grants capped by the linked user). Downstream code that used them for raw-grant introspection should use `get_all_permissions()` instead.
- **Inline writes are validated like the admin.** Inline items targeting fields that are readonly or not declared on the inline now return errors instead of writing. Clients depending on the old behavior must update the inline's `fields`/`readonly_fields`.
- **Notifications get no response body.** Any JSON-RPC request without an `id` (including all of `notifications/*`) returns an empty HTTP 202; only requests with an `id` receive envelopes.
- **`related_*` null relations changed shape.** Empty forward FK/O2O and reverse O2O now return `{"type": "single", "result": null}` instead of a `value` string or an internal error.

### From 0.5.x to 0.6.0

No migrations. Behavior changes to review:

- **`mcp_expose = False` models are no longer callable.** If any client relied on calling tools for a registered-but-not-exposed model, set `mcp_expose = True` on that admin.
- **Row scoping now applies everywhere.** `update_*`, `delete_*`, `bulk_*`, `related_*`, `history_*`, and `autocomplete_*` honor `ModelAdmin.get_queryset(request)`; rows outside the admin queryset now return "not found".
- **`related_*` no longer returns plain field values.** Only actual relations are served; clients reading non-relation attributes through it must use `get_*` instead.
- **Related/inline reads require view permission on the related model.** Grant the token `view` permission on inline/related models it should keep seeing through `include_inlines`/`include_related`/`related_*`.
- **JSON-RPC error responses changed shape.** Parse errors, unknown methods, and invalid params now arrive as JSON-RPC error envelopes (`-32700`/`-32601`/`-32602`) with HTTP 200, and `notifications/initialized` returns an empty HTTP 202. Clients checking for HTTP 400/500 on these paths must read `error.code` instead.
- `MCPToken.last_used_at` now updates at most once per `MCP_LAST_USED_RESOLUTION` seconds (default 60). Set the setting to `0` to restore per-request writes.

### From 0.4.x to 0.5.0

Authorization changed from the linked user's permissions to the token's own permissions (capped by the user's). Before or immediately after upgrading:

1. Update the package and run migrations:
   ```bash
   pip install --upgrade django-admin-mcp
   python manage.py migrate django_admin_mcp
   ```

2. Grant each existing token the permissions or groups it needs (in the MCP Token admin, or via `token.permissions` / `token.groups`). Tokens without grants are denied every operation, regardless of their user's permissions — including superusers.

3. Optionally revisit `expires_at`: blank in the admin form now means "never expires" instead of the 90-day default.

### From 0.1.x to 0.2.x

Token format has changed. You must:

1. Update the package:
   ```bash
   pip install --upgrade django-admin-mcp
   ```

2. Run migrations:
   ```bash
   python manage.py migrate django_admin_mcp
   ```

3. Recreate all tokens (token format changed to `mcp_<key>.<secret>`)

### From Pre-release to 0.1.0

If you were using a pre-release version:

1. Update the package:
   ```bash
   pip install --upgrade django-admin-mcp
   ```

2. Run migrations:
   ```bash
   python manage.py migrate django_admin_mcp
   ```

3. Recreate any tokens (token format may have changed)

---

## Deprecation Policy

- Features are deprecated for at least one minor version before removal
- Deprecated features will emit warnings
- Migration guides are provided for breaking changes
