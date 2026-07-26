# Repository working rules

1. Read `docs/BASELINE.md` and `docs/PROJECT_EXPERIENCE.zh-CN.md` before changing gameplay files.
2. Treat `src/` as the frozen v6.4 release baseline (byte-identical to generator output); update `tests/baseline.sha256` only after user-declared in-game acceptance.
3. Do not grant technologies, ship presets, or ships to a design-reference country.
4. Do not reintroduce bare `create_ship` for the verified Hungarian repeat-delivery paths.
5. Keep localisation values on one physical line; use `\n` for in-game line breaks.
6. Preserve UTF-8 BOM in localisation YML files and avoid cosmetic rewrites of stable OOB files.
7. Distinguish static checks, log evidence, user in-game confirmation, stable baselines, accepted limitations, and untested scope.
8. Do not claim that the final v6.3 logs were empty; no final blank log set was submitted after the user's stability confirmation.
9. Do not mix source or conclusions from other HOI4 mod projects into this repository.
10. Do not create GitHub Releases, modify Steam Workshop content, force-push, rewrite history, or delete tags without explicit user authorization.

