# Devlog: nobody's spreadsheet says "customer,email,product,amount"

Real order sheets — the ones small businesses actually keep — use headers
like `Customer Name`, `Email Address`, `Item` and `Amount (₦)`. The reader
used to reject those files with "Missing required columns", even though
every value it needed was right there.

Now common header spellings map onto the canonical columns:

| Sheet header | Column |
| --- | --- |
| Customer Name, Client, Buyer Name, Full Name | `customer` |
| Email Address, E-mail, Mail | `email` |
| Product Name, Item, Goods | `product` |
| Amount (₦), Amount (NGN), Total, Price | `amount` |

Punctuation and currency marks are ignored while matching, and unknown
columns (say, `Order Date`) pass through untouched.

One guard matters more than the aliases: if a sheet has **both** `Amount`
and `Total`, those two columns would silently overwrite each other in
every record. That now fails loudly, naming both headers, so the sheet
gets fixed instead of the numbers quietly going wrong.

Automation lesson: meet the input people actually produce, but never let
two sources of truth merge in silence.
