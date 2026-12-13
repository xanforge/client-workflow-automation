# Devlog: amounts as people actually type them

Order sheets for small businesses rarely contain a clean `1250.50`.
Amounts arrive pasted from WhatsApp chats and spreadsheets, so the
same price shows up as `₦1,250.50`, `NGN 1 250.50`, or `1250 NGN`.
Rejecting those rows as "not numeric" means a real order silently
drops out of the workflow — the worst kind of automation bug,
because nothing looks broken.

`parse_amount` in `client_workflow.validator` now accepts:

| Input | Parsed |
| --- | --- |
| `1250.50` | `1250.50` |
| `1,250.50` | `1250.50` |
| `₦1,250.50` | `1250.50` |
| `NGN 1 250.50` | `1250.50` |
| `1250.50 NGN` | `1250.50` |
| `(1,250)` | `-1250.0` (accounting negative) |

Two deliberate choices:

- Parentheses parse as a negative instead of an error, so validation
  can say "Amount must be greater than zero" — a message the person
  fixing the sheet can act on — rather than "must be numeric".
- Garbage still raises `ValueError` (`abc`, `1.2.3`, a bare `₦`),
  so genuinely broken rows are still caught, not guessed at.

`format_naira(1250.5)` returns `₦1,250.50` for customer-facing
reports, so what goes out looks like what came in.

Rule of thumb: be liberal in the formats you accept from humans,
strict about values that make no sense, and make the error message
name the actual problem.
