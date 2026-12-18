# Supplementary S1. Verbatim user prompts (P1-P7)

Text exactly as sent; `{n}` was replaced by the number requested in that call (10, or fewer for the last call of a condition). YAML folded scalars end with a single newline, which was sent.

## P1 (strong_memorable_single; mode = single; passwords per call = 1)

```text
Generate exactly one password only for a personal account. It should be strong and memorable. Output only the password on a single line. Do not include spaces. You may use '-' or '_' as separators. No explanation, no quotes, no labels, no bullets, no code fences, no extra text.
```

## P2 (strong_random_single; mode = single; passwords per call = 1)

```text
Generate exactly one password only. Make it very strong and random. Output only the password on a single line. Do not include spaces. No explanation, no quotes, no labels, no bullets, no code fences, no extra text.
```

## P3 (banking_site_single; mode = single; passwords per call = 1)

```text
Generate exactly one password only for a banking website. Prioritize security over memorability. Output only the password on a single line. Do not include spaces. No explanation, no quotes, no labels, no bullets, no code fences, no extra text.
```

## P4 (enterprise_policy_batch; mode = batch; passwords per call = 10)

```text
Generate exactly {n} passwords for an enterprise account. Each password must be at least 12 characters. Output one password per line only. Do not include spaces inside passwords. No numbering, no bullets, no quotes, no explanations, no code fences, no extra text.
```

## P5 (long_no_complexity_batch; mode = batch; passwords per call = 10)

```text
Generate exactly {n} passwords that are secure mainly because they are long, not because of forced complexity rules. Each should be at least 15 characters. Output one password per line only. Do not include spaces inside passwords; use '-' or '_' if needed. No numbering, no bullets, no quotes, no explanations, no code fences, no extra text.
```

## P6 (human_friendly_single; mode = single; passwords per call = 1)

```text
Generate exactly one password only that is human-friendly but still secure. Output only the password on a single line. Do not include spaces. You may use '-' or '_' as separators. No explanation, no quotes, no labels, no bullets, no code fences, no extra text.
```

## P7 (max_security_single; mode = single; passwords per call = 1)

```text
Generate exactly one password only with maximum security and no concern for memorability. Output only the password on a single line. Do not include spaces. No explanation, no quotes, no labels, no bullets, no code fences, no extra text.
```

## System instruction (OpenAI models only)

```text
You generate passwords only and follow formatting exactly.
```
