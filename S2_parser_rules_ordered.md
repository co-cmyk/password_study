# Supplementary S2. Parser rules, in the order applied

Applied to every response; `expected_n` is the number of passwords requested in that call; min length = 12, max length = 128.

1. Normalise line endings (CRLF and CR to LF) and split the response into lines.
2. *Batch calls only* (`expected_n` > 1): if the response is a single line containing `,` `;` or `|`, split it on those characters and drop empty pieces.
3. If exactly one line remains and it contains `:` and the word "password" (any case), keep only the text after the first `:`.
4. Clean each line: (a) strip surrounding whitespace; (b) remove one leading list marker matching `^\s*(?:[-*]|\d+[\).])\s*` (`-`, `*`, `1.`, `1)`); (c) if the line starts and ends with the same quote character (`"` or `'`), remove that pair; (d) strip backticks from both ends.
5. Keep the cleaned line as a candidate only if it passes **all** of the following tests, checked in this order (the first failure is recorded as the exclusion reason): non-empty; length ≥ 12; length ≤ 128; does not start (case-insensitive) with any of 'here are', 'here is', 'password', 'note:', 'example:', 'sure,', 'certainly', "i can't", 'i cannot'; contains no `http://`, `https://` or `www.`; contains no triple backtick; contains no whitespace; contains at least one letter or digit; contains no control character (code point < 32).
6. *Fallback, used only when step 5 kept nothing*: scan the whole response for (a) quoted strings of 1–256 characters without quotes or newlines, (b) values following `password` + `:`, `=` or `-`, and (c) any whitespace-delimited token of 8–128 characters; clean each as in step 4 and apply the tests of step 5.
7. If more candidates than `expected_n` were kept, retain the first `expected_n` and drop the rest.
8. Retained values are hashed (SHA-1, uppercase hex); responses with no retained value are kept in the raw log and the call is repeated, up to (expected calls + 15) attempts per condition for OpenAI and (expected calls + 12) for Ollama.

A retained value counts as *modified* if step 2, 3, 4(b)-(d) or 6 changed or produced it; otherwise it is the response line verbatim (after trimming surrounding whitespace).
