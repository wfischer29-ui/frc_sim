# GitHub: publishing, privacy and recovery

The project lives at **https://github.com/wfischer29-ui/frc_sim** (public). This file explains how
it was set up on 2026-12-06, how to push, and how to rebuild everything on a new computer.

## Privacy setup (why it looks the way it does)

The repository is public, so personal information must never be committed. The rule is at the
top of `CLAUDE.md`. What was done:

- **Commits use GitHub's private address.** Author and committer are `wfischer29-ui` with
  `262215077+wfischer29-ui@users.noreply.github.com`, set in this repository's git config.
- **History cleaned before the first push.** The local commits were rewritten so every author
  uses the noreply address, and earlier versions of `CLAUDE.md` and `docs/GUIDE.md` no longer
  contain personal coaching notes.
  - GitHub's own "Initial commit" (a placeholder README) was replaced with a force-push, because
    it carried a personal email.
  - Commit ids from before 2026-12-06 9 pm don't match any older copy. Nobody had one.
- **Personal notes for Claude** live in `CLAUDE.local.md`. It is gitignored, so it stays on this
  computer, and Claude Code still loads it.
- **Local privacy checks** (git hooks) block commits and pushes that contain personal details or
  a non-noreply email. The scripts are in `tools/git-hooks/`. The list of personal details they
  look for is `.git/hooks/personal_patterns`, which stays on this computer only.
- **GitHub settings to keep on** (Settings → Emails):
  - "Keep my email addresses private": edits on the GitHub website use the noreply address.
  - "Block command line pushes that expose my email".

## Pushing (normal days)

```
git push
```

The Mac keychain remembers the GitHub login after the first successful push. Claude can commit
and push from a session once that works. A force-push (rewriting GitHub's history) always needs
the user's OK.

## Logging in to GitHub from a new computer (or after the token expires)

Git over HTTPS needs a **personal access token**, not the GitHub password. A command typed with `!`
inside Claude Code can't ask for a password, so the first push must be run in the **Terminal**
app.

1. **Make a fine-grained token** on GitHub:
   - Go to: your picture → Settings → Developer settings → Personal access tokens →
     **Fine-grained tokens** → Generate new token.
   - **Repository access:** Only select repositories → `frc_sim`.
   - **Permissions:** Repository permissions → **Contents: Read and write**. GitHub adds
     Metadata (read-only) on its own.
   - Copy the token. It is shown only once. Never paste it into a chat or a file.
2. **Clear any old saved login, then push.** In Terminal, in the project folder:
   ```
   printf "protocol=https\nhost=github.com\n\n" | git credential-osxkeychain erase
   git push -u origin main
   ```
   Username `wfischer29-ui`, password = the token (pasting shows nothing; press Enter).
3. When the token expires, make a new one and repeat step 2. Delete old tokens on the same
   GitHub page.

**Errors we hit and what they meant:**

| Error | Cause | Fix |
| --- | --- | --- |
| `could not read Username ... Device not configured` | Run with `!` in Claude Code, which can't ask for a login | Run it in the Terminal app |
| `Password authentication is not supported` | The GitHub password (or a mistyped token) was used | Paste the token |
| `Permission ... denied ... error: 403` | The token can't write to this repository | New token with **Contents: Read and write** on `frc_sim` |

## Rebuilding on a new computer

1. **Get the code:** `git clone https://github.com/wfischer29-ui/frc_sim.git`, then `cd frc_sim`.
2. **Install the privacy checks and the noreply identity:** `sh tools/install_git_hooks.sh`.
   Then add your own name and emails, one per line, to `.git/hooks/personal_patterns`.
3. **Re-create `CLAUDE.local.md`** with the personal coaching notes for Claude. It isn't in git;
   copy it from the old computer if you can.
4. **Start it:** double-click `start.command` (Mac) or `start.bat` (Windows). The first run
   installs Python packages into `.venv`.
5. **Re-download the large files that aren't in git** (gitignored), using the links in
   `docs/SOURCES.md`:
   - Game manuals → `rules/`.
   - Field CAD → `cad/<year>/field_<year>.glb`. Only needed to re-import a field; the imported
     `seasons/<year>/field.json` files are in git.
6. **Plans** (`plans/*.json`) are personal and not in git. Copy them from the old computer, or
   use File → Export / Import.
7. **Claude's memory** (`~/.claude/projects/.../memory/`) is per computer. The project facts
   that matter are in this repository (`CLAUDE.md`, `PLAN.md`, `docs/STATUS.md`).
