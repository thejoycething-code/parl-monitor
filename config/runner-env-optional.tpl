# Optional secret lines of the Mac Mini's ~/runner/env (tools/mini_secrets.sh, step 2b).
# Same form as runner-env.tpl, but a line whose reference does not resolve is left out
# with a warning instead of failing the rebuild. Never write a reference in a comment.
# HF_TOKEN: Hugging Face read token (CitizenGO vault, item Huggingface, its custom field),
# for tools/de_oldp_dump.py (Open Legal Data's gated download, 26 December 2026).
HF_TOKEN='{{ pass://CitizenGO/Huggingface/Hugging Face read token }}'
