# Working on the PS5 port

The target is the native PS5 edition of Fallout 4 on retail hardware. Work only in this repository. Treat the neighboring F4UA archive and every Bethesda master as read-only inputs. Keep working binaries and private evidence under `build/` or `local/`.

Keep only original source, original test text, documentation and metadata in Git. Inspect the staged diff and filenames before committing. Do not include game records, extracted translations, packaged fonts, SWFs, stock strings, plugins, archives or screenshots. Keep the English and Ukrainian guides in sync.

After each completed change, verify it, commit your own edits and push the working branch to `origin`. Leave unrelated local edits for their author.

For each player-facing update, prepare bilingual notes under `releases/X.Y.Z.md` and use a new version for the existing Bethesda Creation. Once the author confirms the update is live, advance `VERSION` on `main` to that same number. This triggers the matching GitHub Release. Use a patch increment for fixes and a minor increment for a new feature. Repository maintenance alone keeps the current version.

Keep the main project folder’s `install.cmd` pointed at the worktree containing the current retail fixes. Verify that entry point after each fix.

Use stock game assets and official Bethesda Creations for console delivery. Tools on the authoring machine may use Python's standard library and the Creation Kit. The console must run independently of those tools, F4SE, scripts supplied by PC mods and modified system software.

Resolve translations against the exact owning master, table kind, string ID, record and field. Preserve master order, record identity, references and other field values. Stop a conversion on an ambiguous match. The initial probe contains only the BobbyPin override from Fallout4.esm and original diagnostic text.

Run `python -m unittest discover -s tests -v` from the repository root. When auditing the archive, run `python tools/inventory.py ../F4UA.7z` with a 7z-capable bsdtar. Record CK and game builds when testing. Mark retail verification complete only after the enable, relaunch and disable checks in the test record. Obtain explicit user approval before publishing any Creation.
