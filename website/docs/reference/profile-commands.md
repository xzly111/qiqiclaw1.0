---
sidebar_position: 7
---

# Profile Commands Reference

This page covers all commands related to [QiQi claw profiles](../user-guide/profiles.md). For general CLI commands, see [CLI Commands Reference](./cli-commands.md).

## `qiqiclaw profile`

```bash
qiqiclaw profile <subcommand>
```

Top-level command for managing profiles. Running `qiqiclaw profile` without a subcommand shows help.

| Subcommand | Description |
|------------|-------------|
| `list` | List all profiles. |
| `use` | Set the active (default) profile. |
| `create` | Create a new profile. |
| `delete` | Delete a profile. |
| `show` | Show details about a profile. |
| `alias` | Regenerate the shell alias for a profile. |
| `rename` | Rename a profile. |
| `export` | Export a profile to a tar.gz archive. |
| `import` | Import a profile from a tar.gz archive. |

## `qiqiclaw profile list`

```bash
qiqiclaw profile list
```

Lists all profiles. The currently active profile is marked with `*`.

**Example:**

```bash
$ qiqiclaw profile list
  default
* work
  dev
  personal
```

No options.

## `qiqiclaw profile use`

```bash
qiqiclaw profile use <name>
```

Sets `<name>` as the active profile. All subsequent `qiqiclaw` commands (without `-p`) will use this profile.

| Argument | Description |
|----------|-------------|
| `<name>` | Profile name to activate. Use `default` to return to the base profile. |

**Example:**

```bash
qiqiclaw profile use work
qiqiclaw profile use default
```

## `qiqiclaw profile create`

```bash
qiqiclaw profile create <name> [options]
```

Creates a new profile.

| Argument / Option | Description |
|-------------------|-------------|
| `<name>` | Name for the new profile. Must be a valid directory name (alphanumeric, hyphens, underscores). |
| `--clone` | Copy `config.yaml`, `.env`, and `SOUL.md` from the current profile. |
| `--clone-all` | Copy everything (config, memories, skills, sessions, state) from the current profile. |
| `--clone-from <profile>` | Clone from a specific profile instead of the current one. Used with `--clone` or `--clone-all`. |
| `--no-alias` | Skip wrapper script creation. |

Creating a profile does **not** make that profile directory the default project/workspace directory for terminal commands. If you want a profile to start in a specific project, set `terminal.cwd` in that profile's `config.yaml`.

**Examples:**

```bash
# Blank profile — needs full setup
qiqiclaw profile create mybot

# Clone config only from current profile
qiqiclaw profile create work --clone

# Clone everything from current profile
qiqiclaw profile create backup --clone-all

# Clone config from a specific profile
qiqiclaw profile create work2 --clone --clone-from work
```

## `qiqiclaw profile delete`

```bash
qiqiclaw profile delete <name> [options]
```

Deletes a profile and removes its shell alias.

| Argument / Option | Description |
|-------------------|-------------|
| `<name>` | Profile to delete. |
| `--yes`, `-y` | Skip confirmation prompt. |

**Example:**

```bash
qiqiclaw profile delete mybot
qiqiclaw profile delete mybot --yes
```

:::warning
This permanently deletes the profile's entire directory including all config, memories, sessions, and skills. Cannot delete the currently active profile.
:::

## `qiqiclaw profile show`

```bash
qiqiclaw profile show <name>
```

Displays details about a profile including its home directory, configured model, gateway status, skills count, and configuration file status.

This shows the profile's QiQi claw home directory, not the terminal working directory. Terminal commands start from `terminal.cwd` (or the launch directory on the local backend when `cwd: "."`).

| Argument | Description |
|----------|-------------|
| `<name>` | Profile to inspect. |

**Example:**

```bash
$ qiqiclaw profile show work
Profile: work
Path:    ~/.qiqiclaw/profiles/work
Model:   anthropic/claude-sonnet-4 (anthropic)
Gateway: stopped
Skills:  12
.env:    exists
SOUL.md: exists
Alias:   ~/.local/bin/work
```

## `qiqiclaw profile alias`

```bash
qiqiclaw profile alias <name> [options]
```

Regenerates the shell alias script at `~/.local/bin/<name>`. Useful if the alias was accidentally deleted or if you need to update it after moving your QiQi claw installation.

| Argument / Option | Description |
|-------------------|-------------|
| `<name>` | Profile to create/update the alias for. |
| `--remove` | Remove the wrapper script instead of creating it. |
| `--name <alias>` | Custom alias name (default: profile name). |

**Example:**

```bash
qiqiclaw profile alias work
# Creates/updates ~/.local/bin/work

qiqiclaw profile alias work --name mywork
# Creates ~/.local/bin/mywork

qiqiclaw profile alias work --remove
# Removes the wrapper script
```

## `qiqiclaw profile rename`

```bash
qiqiclaw profile rename <old-name> <new-name>
```

Renames a profile. Updates the directory and shell alias.

| Argument | Description |
|----------|-------------|
| `<old-name>` | Current profile name. |
| `<new-name>` | New profile name. |

**Example:**

```bash
qiqiclaw profile rename mybot assistant
# ~/.qiqiclaw/profiles/mybot → ~/.qiqiclaw/profiles/assistant
# ~/.local/bin/mybot → ~/.local/bin/assistant
```

## `qiqiclaw profile export`

```bash
qiqiclaw profile export <name> [options]
```

Exports a profile as a compressed tar.gz archive.

| Argument / Option | Description |
|-------------------|-------------|
| `<name>` | Profile to export. |
| `-o`, `--output <path>` | Output file path (default: `<name>.tar.gz`). |

**Example:**

```bash
qiqiclaw profile export work
# Creates work.tar.gz in the current directory

qiqiclaw profile export work -o ./work-2026-03-29.tar.gz
```

## `qiqiclaw profile import`

```bash
qiqiclaw profile import <archive> [options]
```

Imports a profile from a tar.gz archive.

| Argument / Option | Description |
|-------------------|-------------|
| `<archive>` | Path to the tar.gz archive to import. |
| `--name <name>` | Name for the imported profile (default: inferred from archive). |

**Example:**

```bash
qiqiclaw profile import ./work-2026-03-29.tar.gz
# Infers profile name from the archive

qiqiclaw profile import ./work-2026-03-29.tar.gz --name work-restored
```

## `qiqiclaw -p` / `qiqiclaw --profile`

```bash
qiqiclaw -p <name> <command> [options]
qiqiclaw --profile <name> <command> [options]
```

Global flag to run any QiQi claw command under a specific profile without changing the sticky default. This overrides the active profile for the duration of the command.

| Option | Description |
|--------|-------------|
| `-p <name>`, `--profile <name>` | Profile to use for this command. |

**Examples:**

```bash
qiqiclaw -p work chat -q "Check the server status"
qiqiclaw --profile dev gateway start
qiqiclaw -p personal skills list
qiqiclaw -p work config edit
```

## `qiqiclaw completion`

```bash
qiqiclaw completion <shell>
```

Generates shell completion scripts. Includes completions for profile names and profile subcommands.

| Argument | Description |
|----------|-------------|
| `<shell>` | Shell to generate completions for: `bash` or `zsh`. |

**Examples:**

```bash
# Install completions
qiqiclaw completion bash >> ~/.bashrc
qiqiclaw completion zsh >> ~/.zshrc

# Reload shell
source ~/.bashrc
```

After installation, tab completion works for:
- `qiqiclaw profile <TAB>` — subcommands (list, use, create, etc.)
- `qiqiclaw profile use <TAB>` — profile names
- `qiqiclaw -p <TAB>` — profile names

## See also

- [Profiles User Guide](../user-guide/profiles.md)
- [CLI Commands Reference](./cli-commands.md)
- [FAQ — Profiles section](./faq.md#profiles)
