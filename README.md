# editable-ppt-reconstruction

[中文文档](README.zh-CN.md)

An AI agent skill and verification toolkit for reconstructing **fully editable, high-fidelity, properly sequenced `.pptx` decks** and structured lecture notes from **on-site slide photos, screenshots, and audio recordings/transcripts**.

> Built on an evidence-first delivery contract: photos, audio segments, and transcripts are treated as verifiable evidence — never dump whole slide photos as background images to fake a reconstruction.

## Key Capabilities

- **Evidence-First Inventory & Perspective Guardrails**: Protects raw inputs read-only; detects false auto-crop red flags (e.g., cropping only a logo/chart card instead of the full 16:9 screen).
- **Many-to-One Slide Mapping (`slide_id`)**: Maps multiple photos, close-up shots, and overlapping audio segments to each logical slide with explicit confidence levels (`High / Medium / Low`) and `[待确认]` tracking.
- **100% Editable Objects**: Rebuilds text boxes, native tables, flow shapes/connectors, and editable charts; discloses every image's `asset_role` (`extracted-original` / `official-replacement` / `generated-substitute`).
- **Visual-Only Fallback PDF Builder (`scripts/build_visual_pdf.py`)**: Compiles validated consecutive PNG slide renders (`1..N`) into a visual preview PDF with aspect-ratio enforcement, duplicate detection, and SHA-256 manifest verification when CJK font export in headless office suites fails — while keeping `.pptx` as the editable source of truth.
- **Companion Brand Forge**: Works alongside [`ppt-skill-forge`](https://github.com/ryangucheng2022-sudo/ppt-skill-forge) when you also want to distill and enforce a reusable corporate/brand visual design system.

## Repository Structure

```text
editable-ppt-reconstruction/
├── SKILL.md                             # Core skill instructions & delivery contract
├── VERSION                              # 1.0.0
├── agents/openai.yaml                   # Agent interface metadata
├── references/reconstruction-playbook.md # 8-step detailed reconstruction & 1:1 QA manual
├── scripts/build_visual_pdf.py          # Validated PNG -> visual preview PDF + SHA-256 manifest
└── tests/test_build_visual_pdf.py       # Offline unit tests
```

## Quick Start

### Install as an Agent Skill

```bash
git clone https://github.com/ryangucheng2022-sudo/editable-ppt-reconstruction.git \
  ~/.codex/skills/editable-ppt-reconstruction
# or for Antigravity / Gemini skills:
# ln -s ~/.codex/skills/editable-ppt-reconstruction ~/.gemini/config/skills/editable-ppt-reconstruction
```

### Build a Verified Visual Preview PDF from Slide Renders

Requires `reportlab` (`pip install reportlab`):

```bash
python3 scripts/build_visual_pdf.py \
  ./slides_png ./preview.pdf \
  --expected-count 12 \
  --title "Lecture Deck Preview"
```

Outputs `preview.pdf` plus `preview.pdf.manifest.json` with per-page SHA-256 digests and aspect-ratio verification.

## Verification

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT License — see [LICENSE](LICENSE).
