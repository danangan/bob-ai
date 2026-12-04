# Secrets

A user can save values for other features, such as integrations, to use. Only secrets exist now. A secret is encrypted and never shown again.

## Sub-features

- `secret-add` saves a secret, always encrypted.
- `secret-replace` replaces a secret with the same name.
- `secret-retry` hides old values if the list can't be refreshed, until `Retry` works.
- `secret-delete` deletes one after confirmation.

## How to get to it (user POV)

- Choose `Secrets` in the `Settings` submenu.
- Choose `Secrets` from an instance's form (see [Integrations](./integrations.md)).

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- Only use the made-up values below.

Steps:

- **Open the page.** Run `v click link "Secrets"`, `v wait "No secrets yet."` and `v capture secrets/empty`. There is one list, and no type control.
- **Add a secret.** The name is in lowercase. Run `v fill "Name" "my_token"`, `v fill "Value" "my-hidden-value"`, `v capture secrets/entered`, `v click button "Save"`, `v click-text "Saved"`, `v wait "MY_TOKEN"` and `v capture secrets/saved`. The value is hidden while it's entered, and the name changes to capitals. After saving, the form is empty and the secret is listed with asterisks.
- **Check the secret can't be read.** Run `v reload`, `v wait "MY_TOKEN"`, `v api GET /variables`, `v db "SELECT name, length(value) > 0 AS has_value, value LIKE '%my-hidden-value%' AS has_plain_text FROM variables"` and `v capture secrets/reloaded`. The API returns `null` for its value, `has_value` is 1, and `has_plain_text` is 0.
- **Replace the secret.** Run `v db "SELECT updated_at FROM variables WHERE name = 'MY_TOKEN'"`, `v click link "Replace MY_TOKEN"`, `v wait "This replaces the saved secret."`, `v capture secrets/replace`, `v fill "Value" "new-hidden-value"`, `v click button "Save"`, `v click-text "Saved"` and `v db "SELECT updated_at, value LIKE '%hidden-value%' AS has_plain_text FROM variables WHERE name = 'MY_TOKEN'"`. The form has its name, but not its value. There's still one `MY_TOKEN`, `has_plain_text` is 0, and `updated_at` has changed.
- **Replace it from the empty form.** Run `v fill "Name" "my_token"`, `v wait "This replaces the saved secret."`, `v fill "Value" "third-hidden-value"`, `v click button "Save"`, `v click-text "Saved"` and `v wait "MY_TOKEN"`. Saving with the same name replaces it instead of adding a second row.
- **Reject an invalid name.** Run `v fill "Name" "1-BAD"`, `v fill "Value" "x"`, `v click button "Save"` and `v db "SELECT name FROM variables ORDER BY name"`. It isn't saved.
- **Retry a failed refresh.** In development, the page loads them twice. Run `v fail GET /variables`, `v fail GET /variables`, `v click link "General"`, `v click link "Secrets"`, `v wait "Stub API failure"`, `v snapshot` and `v capture secrets/failed`. The saved list is hidden, not stale.
- **Delete the secret.** Run `v click button "Retry"`, `v wait "MY_TOKEN"`, `v click button "Delete MY_TOKEN"`, `v wait "Delete MY_TOKEN?"`, `v capture secrets/delete`, `v click button "Delete"`, `v gone "MY_TOKEN"` and `v db "SELECT name FROM variables"`. It's gone.

## Gotchas

- The label is `Secrets`, not `Secrets and variables`. There is no Variables list, type toggle, or plain-text option in the UI.
- `v wait "Saved"` also matches the list's description, so it can pass before the value is saved. `v click-text "Saved"` waits for the form's message.
- `actions.jsonl` has the values you enter, so never use real ones.
- The secret's dots are only a style, since it has to keep line breaks. The ARIA tree has its text while it's being entered, but not after it's saved.
- The browser shows its own message for an invalid name. Check that nothing was saved.
- The backend still stores a `secret` flag and can hold non-secret rows, but the UI only creates secrets.
