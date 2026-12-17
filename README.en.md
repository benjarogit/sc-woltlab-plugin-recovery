# WoltLab Plugin Recovery Tool

> Emergency recovery for WoltLab Suite 6.0+ — repairs the ACP, uninstalls broken plugins, restores missing plugin files, and clears caches when the admin panel is inaccessible.

**Language / Sprache:** [English](README.en.md) | [Deutsch](README.md)

[![Release](https://img.shields.io/github/v/release/benjarogit/sc-woltlab-plugin-recovery)](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases)
![WoltLab Suite](https://img.shields.io/badge/WoltLab%20Suite-6.0+-blue.svg)
![PHP](https://img.shields.io/badge/PHP-8.1+-purple.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

<p align="center">
  <img src="https://github.com/user-attachments/assets/387d02cb-4d84-47e9-8d2b-aac2cebccf8a" width="100%">
</p>

## Installation

Download everything from **[Releases](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases)** — do not use “Download ZIP” on the repo page.

1. **[Download `plugin-recovery-tool.php`](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases/latest/download/plugin-recovery-tool.php)** and upload it to your **WoltLab root** (same folder as `global.php`).
2. Open `https://your-domain.com/plugin-recovery-tool.php` in your browser.
3. Complete auth (below) — the tool then downloads **`recovery-X.Y.Z.tar.gz`** from the [latest release](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases/latest) and extracts it to `recovery-tool/`.
4. If automatic download fails, use the link on the tool’s page and extract the archive into `recovery-tool/` manually.

```
your-woltlab-root/
├── global.php
├── plugin-recovery-tool.php
├── plugin-recovery-auth.php      ← after upload
└── recovery-tool/                ← created by the tool
```

**Upgrading from 1.x:** Replace the old `plugin-recovery-tool.php` with the new release file. The auth flow is unchanged.

### Sign-in (auth file)

On first visit the tool creates `plugin-recovery-auth.php` **on your server** (same idea as WoltLab’s [recovery tool](https://manual.woltlab.com/de/recovery-tool/)):

1. Open the tool URL in your browser  
2. Download `plugin-recovery-auth.php` from the server and upload it back to the same folder  
3. Click **“Start Recovery Tool”** — valid for **24 hours**

### Remove when done

Use **“Remove Recovery Tool completely”** in the tool. It deletes itself, the auth file, the `recovery-tool/` folder, `uploads/`, and recovery logs under `log/`. **Do not leave it on the server.**

---

## When to use it

- ACP errors such as “Call to a member function toHtml() on null”
- Failed plugin install broke the admin panel
- `ClassNotFoundException` after partial deletion of plugin files
- You need to remove a plugin but the ACP is unreachable
- Caches must be cleared and nothing else works
- Reset an admin password without the ACP

## Modes

| Mode | Purpose |
|------|---------|
| **ACP Repair** | Remove broken ACP menu items by package ID or archive |
| **Plugin Uninstall** | Fully remove a plugin from database and filesystem (wizard with backup) |
| **User Management** | Search users, password, groups, email, 2FA |
| **Cache Clear** | Clear templates and cache directories |
| **Package List Repair** | Clean orphaned package entries in the database |
| **Repair plugin files** | Restore missing `.class.php` from package archive |
| **Recovery Wizard** | Guided repair: diagnose → plan → execute |

<p align="center">
  <img src="https://github.com/user-attachments/assets/0278a36b-419b-45be-8b60-971c1ff1d3d0" width="100%">
</p>

---

## Features

### ACP Repair

Remove broken ACP menu items (by identifier or uploaded `.tar`/`.tar.gz`), with preview before deletion. Clears cache afterwards.

### Plugin Uninstall

To start a new analysis, enter the package identifier or upload the package archive. Before removing anything, check that the displayed identifier matches the affected package.

3-step wizard: analyse all PIP resources → optional SQL backup → execute. Dry-run available. **Irreversible** — back up your database first.

### User Management

Search users, set passwords, groups, email, activate accounts, disable 2FA.

### Cache Clear

Deletes `tmp/`, `cache/`, `templates/compiled/`, `acp/templates/compiled/` on the filesystem.

### Package List Repair

Cleans orphaned `wcf_package_installation_queue` and `wcf_application` entries.

### Repair plugin files & Recovery Wizard

In the development version, “Repair plugin files” lists missing and modified classes recorded in the package file log, including classes that the bootstrap does not load directly. Missing files are preselected. Select existing files explicitly to overwrite them. You can select the package bootstrap separately. An empty or stale selection copies nothing. Use a trusted archive of the intended version. This repair leaves the options file unchanged.

When you repeat the analysis, the tool also checks registered PHP classes that already match the archive. A warning can therefore appear even when there is no file to select. Compare the file log with your backup. If no registered paths can be determined, the log remains unverified. The comparison includes mixed-case directories such as `lib/system/gridView/`. The case must match the package.

The preview also lists registered PHP scripts under `acp/` missing from the selected file archive for the same application. A log entry alone does not establish that the file is still on disk. Check the package version and backup before treating it as a leftover. The preview deletes nothing. Even after a successful individual repair, the result still flags registered ACP scripts missing from the archive and file log discrepancies for classes already matching the archive. Check these entries against your backup.

After copying, “Repair plugin files” checks each copied PHP class against the SHA-256 digest in the package file log. A warning identifies each file whose digest differs or cannot be verified unambiguously. This can happen after an interrupted update. Compare the package version, file log and any additional files with your backup. The individual repair leaves the log and extra files untouched. The separately selectable bootstrap is outside this check.

Upload the package archive. In the development version, the wizard’s file preview checks the selected classes against the declared file archives. It reports missing source files and lists the package bootstrap when it will be synchronized. The preview leaves installed files unchanged. Review the selection and back up the affected files before proceeding. The repair can overwrite existing files.

The summary lists classes and the package bootstrap separately. A missing requested class or a failed copy triggers a warning that stays visible through the final summary. The preview checks source files. Only the actual copy confirms that the destination is writable.

**Adding options (development version).** If constants are missing, you can select step 5a. Use only a trusted package. Check the preview for a single source for the global `options.inc.php`. If multiple sources are possible, the file remains unchanged. The wizard accepts only definitions guarded by `defined` with literal strings, integers or booleans. It saves a backup next to the target before replacing it and skips identical sections already imported. This step does not restore settings from the database.

---

### File log after an interrupted update (development version)

This optional step requires shell access in the Suite directory. Keep the site in maintenance mode during repair and prevent concurrent writes. Back up the entire database and all files before the update and again after any interruption. Set `PRIVATE` to the absolute path of a fresh private directory outside the web root on the same filesystem, with mode 0700. Substitute your package identifier.

Capture the working state before the update. Keep each output separately. Use only unmodified inventories from trusted backups of the same installation.

```sh
umask 077
php recovery-tool/file-log.php capture com.example.demo > "$PRIVATE/before.json"
```

If the update fails, capture the failed state before attempting any repair. Stop if files and registrations already disagree.

```sh
php recovery-tool/file-log.php capture com.example.demo > "$PRIVATE/failed.json"
```

Restore the original package files. Leave any newly added ACP script in place. Check the package version and resolve pending installations separately. Preview requires an empty installation queue and an InnoDB file log.

```sh
php recovery-tool/file-log.php preview "$PRIVATE/before.json" "$PRIVATE/failed.json" "$PRIVATE"
```

Review every proposed path and the quarantine location. If everything matches, set `CONFIRMATION` to the `confirmation` value from this preview. It binds the inputs but cannot authenticate their origin.

```sh
php recovery-tool/file-log.php restore "$PRIVATE/before.json" "$PRIVATE/failed.json" "$PRIVATE" "$CONFIRMATION"
```

The tool restores hashes and timestamps in a transaction. It can quarantine at most one unchanged extra PHP script directly under an application's `acp/` directory. The file move is outside the database transaction. If the process stops or the commit outcome is unclear, check quarantine and the database before retrying. Compare the package version, data and functionality with the backup afterwards. Sequence counters remain unchanged.

## Security

- **Delete immediately after use** — full database access
- Auth token expires after 24 hours
- Protected system directories cannot be deleted by accident
- Use the WoltLab ACP for normal uninstalls

## Requirements

- WoltLab Suite 6.0+
- PHP 8.1+
- Write access in the WoltLab directory (including `log/` for error debugging)

## Version & changelog

Current version and release notes: [Releases](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases)

## License

MIT — Copyright (c) 2025 Sunny C.

## Source and development

The development branch also contains `stub/`, `recovery-src/`, `dev/` and offline regression tests. See the [development guide](dev/README.md), [repository instructions](AGENTS.md) and [source provenance](docs/source-import/manifest.json). The existing public history is preserved. Local builds and actual publication are separate operations; the publisher defaults to a local plan. This is not a new version or a recovery certification.
