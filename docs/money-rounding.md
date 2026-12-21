# Devlog: ₦0.004 is greater than zero — and still not an order

Two money bugs hid in one line each.

First, validation only checked `amount > 0`, so `0.004` passed. Then
processing rounded it to two decimals and submitted a **₦0.00 order**
to the API. Greater than zero is not the same as at least one kobo.

Second, the rounding itself was Python's built-in `round()` —
banker's rounding on binary floats. That gives results nobody
invoicing a customer expects:

| Typed | `round(x, 2)` | Now (half-up) |
| --- | --- | --- |
| 2.675 | 2.67 | **2.68** |
| 1250.125 | 1250.12 | **1250.13** |
| 10.005 | 10.01 or 10.00, float-dependent | **10.01** |

The fix is stdlib `decimal`: `Decimal(str(value))` recovers the
decimal the user actually typed, and quantising with `ROUND_HALF_UP`
makes a half-kobo always round up — the rule people assume when they
write an amount down. Validation now also rejects anything that
rounds below ₦0.01, with the reason stated in the report instead of a
silent zero reaching the API. `0.005` still validates: it rounds up
to exactly one kobo.

Automation lesson: validate the value you will actually submit, not
the value before rounding — and never let binary floats decide what
a customer owes.
