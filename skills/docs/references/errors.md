# Errors and what to do

Over MCP a refused call answers `{"error": text, "status": n, "code": c}`; over REST `{"detail": text, "code": c}`.

| Status / code | Meaning | Do |
|---|---|---|
| 401 (`unauthenticated`) | not signed in, token expired or ended | stop; the person must sign in or renew the token |
| 403 `people_only` | only a person may do this | tell the person to do it in Docs |
| 403 `admin_required`, `forbidden` | missing right (shared master data, a space) | tell the person; do not look for another way |
| 403 `ai_token_scope` | the AI token used outside `/mcp` | use MCP |
| 403 `password_change_required` | the person must choose a new password | stop; only `me` works |
| 404 `not_found`, `object_not_found` | does not exist **or** not readable for this person | do not guess other ids |
| 409 (e.g. `asn_taken`, `range_other_space`, `no_iban`, `not_euro`, "already stored") | conflict with the current state | read again, report |
| 409 `retention_shorten` | the destroy date only moves later with `document_update` | if the person wants it earlier or gone: propose `document_retention` with a reason |
| 400 `batch_too_large`, 409 `preview_gone`, `already_undone` | a batch over 5000 documents; a preview older than two hours or run; an undo done | narrow the filter; preview again; nothing to do |
| 400 `bad_amount`, `bad_currency`, `bad_period`, `bad_category`, `cost_incomplete`, `bad_option`, `bad_date`, `unknown_field`, `currency_required` | invalid value (an amount range needs its currency) | fix the value, never round it away |
| 400 `tag_parent_self`, `tag_cycle`, `tag_too_deep`, `tag_parent_status`, 404 `tag_parent_not_found`, 409 `tag_exists` | `tag_update` / `tag_create` with `parent_id`: under itself, under a tag below it, more than 5 levels, a status tag, a parent that is gone, a second tag of that name under the parent | choose another parent (`tag_list` shows `path`); never rename to get around `tag_exists` without asking |
| 202 `quarantined` | a file was held by the security check (`check` says why) | tell the person; an administrator decides |
| 409 `app_owned` | the document (or a file in the quarantine) belongs to another app (the ERP) | tell the person to change or delete it there; an ERP file in the quarantine only the ERP releases, a person may discard it |
| 403 `owner_app`, `app_only`, `app_scope` | only an app's own service token may do this | do not retry; persons and agents never set `owner_app` |
| 409 `duplicate` | the same file is already stored (`document_id` names it) | use that document |
| 422 `rejected`, `no_einvoice`, `unsupported_format`, `unreadable_xml` | the file was refused / holds no readable e-invoice | report the reasons |
| 404 `not_bank_file`, `not_einvoice` | the document is no bank file / no e-invoice | read it as an ordinary document (`document_get`) |
| 422 `bank_file_unreadable`, `no_page`, `not_copyable` | the file cannot be read or its pages copied that way | report; do not retry blindly |
| 422 `pdf_locked` | a PDF with a password that nobody opened yet | ask the person to open it in Docs; never ask for the password |
| 400 `no_pages`, `no_parts`, `nothing_to_split`, `no_separators`, `spaces_differ`, `bad_angle` | pages: a file without pages, no pages named, the whole document unchanged, no separator sheet found, documents of different spaces, an angle not 0/90/180/270 | fix the request or report |
| 400 `https_only`, `bad_url`, `private_address`; 413 `too_large`; 422 `unsupported_type`; 502 `fetch_failed`, `too_many_redirects`; 504 `fetch_timeout` | `receipt_fetch`: not an https link, an internal address (also after a redirect), too large, no PDF/picture/web page, the host failed or took too long | tell the person; never try another way to reach the address |
| 422 `not_clean`, `no_picture`, `unreadable`; 503 `no_qr_reader` | `receipt_read_qr`: the picture failed the check, is no picture or PDF, cannot be read; no QR reader installed | report |
| 409 `todo_not_connected`, `todo_token_lost`; 502 `todo_unreachable`, `todo_unauthorized`, `todo_scope`, `todo_error`; 400 `todo_address`, `todo_https`, `todo_bad_ref`; 404 `todo_not_found` | OpenTodo (`opentodo.md`): no connection, the stored token unusable, the server not reachable or refusing the token, a read-only token, an address Docs does not connect to, a pasted link of another server, no such task or note | tell the person (connection in Settings › OpenTodo); never ask for the token |
| validation error (MCP `isError`, REST 422) | wrong input shape | check the tool's input schema |
