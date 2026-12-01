# Secrets and variables

A user can save values for other features, such as integrations, to use. Secrets are never shown again.

## Sub-features

- `variable-add` adds a secret or variable.
- `variable-secret` encrypts secrets, and never shows them again.
- `variable-replace` replaces the value and type of one with the same name, using `Replace`, `Edit` or the empty form.
- `variable-plain` asks before saving a secret as plain text.
- `variable-retry` hides old values if the list can't be refreshed, until `Retry` works.
- `variable-delete` deletes one after confirmation.

## How to get to it (user POV)

- Choose `Secrets and variables` in the `Settings` submenu.
- Choose `Secrets and variables` in an instance's form (see [Integrations](./integrations.md)).

## Driving it with verify.mjs

Preconditions:

- A new run, as described in the [baseline](./README.md#baseline-preconditions).
- Only use the made-up values below.

Steps:

- **Open the page.** Run `v click link "General"`, `v wait "LLM server"`, `v click link "Secrets and variables"`, `v wait "No secrets yet."`, `v wait "No variables yet."` and `v capture variables/empty`. Both lists are empty, and `Secret` is selected.
- **Add a secret.** The name is in lowercase. Run `v fill "Name" "my_token"`, `v fill "Value" "my-hidden-value"`, `v capture variables/secret-entered`, `v click button "Save"`, `v click-text "Saved"`, `v wait "MY_TOKEN"` and `v capture variables/secret-saved`. The value is hidden while it's entered, and the name changes to capitals. After saving, the form is empty and the secret is listed with asterisks.
- **Add a variable.** Run `v click button "Variable"`, `v fill "Name" "MY_URL"`, `v fill "Value" "https://one.example"`, `v click button "Save"`, `v wait "https://one.example"` and `v capture variables/variable-saved`. It's listed with its value.
- **Check the secret can't be read.** Run `v reload`, `v wait "MY_TOKEN"`, `v api GET /variables`, `v db "SELECT name, secret, value LIKE '%my-hidden-value%' AS has_plain_text FROM variables ORDER BY name"` and `v capture variables/reloaded`. The API returns `null` for its value, and `has_plain_text` is 0.
- **Edit the variable.** Run `v click link "Edit MY_URL"`, `v wait "This replaces the saved variable."`, `v capture variables/edit`, `v fill "Value" "https://two.example"`, `v click button "Save"`, `v gone "https://one.example"` and `v wait "https://two.example"`. The form has its name, type and value, and the new value is saved.
- **Replace the secret.** Run `v db "SELECT updated_at FROM variables WHERE name = 'MY_TOKEN'"`, `v click link "Replace MY_TOKEN"`, `v wait "This replaces the saved secret."`, `v capture variables/replace`, `v fill "Value" "new-hidden-value"`, `v click button "Save"`, `v click-text "Saved"` and `v db "SELECT updated_at, secret, value LIKE '%hidden-value%' AS has_plain_text FROM variables WHERE name = 'MY_TOKEN'"`. The form has its name and type, but not its value. There's still one `MY_TOKEN`. It's still a secret, `has_plain_text` is 0, and `updated_at` has changed.
- **Replace it from the empty form, and change its type.** Run `v click link "General"`, `v wait "LLM server"`, `v click link "Secrets and variables"`, `v wait "MY_TOKEN"`, `v click button "Variable"`, `v fill "Name" "my_url"`, `v wait "This replaces the saved variable."`, `v click button "Secret"`, `v fill "Value" "https://three.example"`, `v click button "Save"`, `v click-text "Saved"`, `v wait "No variables yet."`, `v capture variables/type-changed` and `v db "SELECT name, secret, value LIKE '%.example%' AS has_plain_text FROM variables ORDER BY name"`. `MY_URL` is now a secret, and `has_plain_text` is 0 for both.
- **Choose `Replace` again after changing the name.** Run `v click link "Replace MY_TOKEN"`, `v wait "This replaces the saved secret."`, `v fill "Name" "MY_URL"`, `v fill "Value" "x"`, `v click link "Replace MY_TOKEN"`, `v snapshot` and `v capture variables/replace-again`. `Name` is `MY_TOKEN` again, and `Value` is empty.
- **Try to save it as plain text.** Run `v click button "Variable"`, `v wait "Save it as plain text?"`, `v fill "Value" "plain-value"`, `v click button "Save"`, `v capture variables/plain-text` and `v db "SELECT secret FROM variables WHERE name = 'MY_TOKEN'"`. It isn't saved, since the checkbox isn't selected. It's still a secret.
- **Confirm it, then make it a secret again.** Run `v click checkbox "Yes, save it as plain text"`, `v click button "Save"`, `v wait "plain-value"`, `v db "SELECT secret, value FROM variables WHERE name = 'MY_TOKEN'"`, `v click link "General"`, `v click link "Secrets and variables"`, `v click link "Edit MY_TOKEN"`, `v click button "Secret"`, `v fill "Value" "hidden-again"`, `v fail GET /variables`, `v click button "Save"`, `v wait "Stub API failure"`, `v gone "MY_TOKEN"`, `v snapshot` and `v capture variables/failed`. It's saved as plain text. After the second save, the list can't be refreshed, so the form, the list and `plain-value` are hidden.
- **Retry.** Run `v click button "Retry"`, `v wait "MY_TOKEN"`, `v gone "Stub API failure"` and `v db "SELECT secret, value LIKE '%hidden-again%' AS has_plain_text FROM variables WHERE name = 'MY_TOKEN'"`. It's a secret, and `has_plain_text` is 0.
- **See `Saved` go away.** Run `v click link "General"`, `v click link "Secrets and variables"`, `v fill "Name" "EXTRA"`, `v fill "Value" "extra"`, `v click button "Save"`, `v click-text "Saved"`, `v click button "Variable"`, `v snapshot` and `v api DELETE /variables/EXTRA`. After choosing `Variable`, the status next to `Save` is empty.
- **Reject an invalid name.** Run `v click link "General"`, `v wait "LLM server"`, `v click link "Secrets and variables"`, `v wait "MY_TOKEN"`, `v fill "Name" "1-BAD"`, `v fill "Value" "x"`, `v click button "Save"` and `v db "SELECT name FROM variables ORDER BY name"`. It isn't saved.
- **Delete the secret.** Run `v click button "Delete MY_TOKEN"`, `v wait "Delete MY_TOKEN?"`, `v capture variables/delete`, `v click button "Delete"`, `v gone "MY_TOKEN"` and `v db "SELECT name FROM variables"`. Only `MY_URL` is left.

## Gotchas

- `v wait "Saved"` also matches the lists' descriptions, so it can pass before the value is saved. `v click-text "Saved"` waits for the form's message.
- `actions.jsonl` has the values you enter, so never use real ones.
- The secret's dots are only a style, since it has to keep line breaks. The ARIA tree has its text while it's being entered, but not after it's saved.
- The browser shows its own message for an invalid name. Check that nothing was saved.
