> **Note for this release.** This folder holds the collection client, parser, configuration files and feature-extraction code used for the February 2026 collection. The notebooks, `.env.example` and dummy provider mentioned below belong to the original starter project and are not included; the analysis is in `../analysis/`.

# AI Password Study Starter Project

End-to-end starter pipeline for a pilot study comparing **LLM-generated passwords** against baseline generators on:
- policy alignment (length, pattern overuse, predictable substitutions)
- strength / guessability (zxcvbn + structural features)
- breach exposure (HIBP k-anonymity range API)
- repeatability / diversity (collision rates)

## Quick start

1. **Create a virtual environment**
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **(Optional) Configure an LLM provider**
   - Copy `.env.example` to `.env` (optional convenience)
   - Set `OPENAI_API_KEY` (for `openai` or `openai_compatible`)
   - Or use `ollama` with a local model (e.g. `llama3.1`)

   > The default pilot config includes a **dummy provider** so the pipeline runs immediately without an API key.

4. **Run the pilot**
   ```bash
   python -m src.run_pilot --config configs/pilot_config.yaml
   ```

5. **Open notebooks**
   ```bash
   jupyter notebook
   ```
   Then open:
   - `notebooks/01_pilot_checks.ipynb`
   - `notebooks/02_main_analysis.ipynb`
   - `notebooks/03_figures_tables.ipynb`

---

## Project layout

```
ai_password_study_starter/
├── configs/
├── data/
│   ├── raw/         # restricted plaintext output (temporary)
│   ├── processed/   # hashed + features (safe for analysis)
│   ├── cache/       # HIBP range cache
│   └── outputs/     # summaries + figures
├── notebooks/
├── prompts/
├── src/
├── requirements.txt
└── README.md
```

---

## Safety and ethics defaults (already built in)

- Uses **synthetic passwords only**
- HIBP checks use **SHA-1 k-anonymity range lookups**
- `Add-Padding: true` supported for HIBP
- Caches HIBP prefix responses to reduce repeat calls
- Processed dataset can be saved **without plaintext passwords**
- Avoids publishing raw password lists (you should only publish aggregate summaries)

---

## Switching from pilot to full study

- Edit `configs/full_config.yaml` (or clone the pilot config)
- Change:
  - `llm.enabled_models`
  - `llm.provider`
  - `llm.samples_per_condition`
  - `hibp.enabled`
  - `hibp.rate_limit_seconds`
- Keep `retain_plaintext_in_processed: false` for safer outputs

---

## Notes

- HIBP range queries may take time on larger runs. Use caching and consider staggered runs.
- `zxcvbn` is optional at runtime; if unavailable, the pipeline will still run with `None` values for zxcvbn features.
- The dummy provider is **only for pipeline testing**, not for final research data.
