<?php
/** Recovery mode: package_file_repair — included by lib/Recovery/router.php */
declare(strict_types=1);

if ($mode === RECOVERY_MODE_PACKAGE_FILE_REPAIR) {
    $fileRepairUrl = recoveryBuildModeUrl(RECOVERY_MODE_PACKAGE_FILE_REPAIR, $authHash);
    $wcfDir = \rtrim(WCF_DIR, '/\\') . \DIRECTORY_SEPARATOR;
    $liveMissing = recoveryFindMissingBootstrapClasses($wcfDir);
    $fileChoices = static function (array $payload, ?array &$matchingHashes = null, ?array &$unmatchedScripts = null) use ($db, $wcfDir, $liveMissing): array {
        $row = recoveryLookupPackageInDatabase($db, $payload['package']);
        $paths = ($row['package'] ?? null) === $payload['package']
            ? recoveryLoadPackageFileLogPaths($db, WCF_N, (int) $row['packageID'])
            : [];

        if (!$paths) {
            // Missing package ownership and a failed lookup both leave the log unverified.
            $matchingHashes = null;
        }

        if ($unmatchedScripts !== null) {
            $unmatchedScripts = recoveryUnmatchedAcpScripts($payload['roots'], $paths);
        }

        return recoveryFileRepairChoices($wcfDir, $payload, $liveMissing, $paths, $matchingHashes);
    };
?>
    <h1>Plugin-Dateien reparieren</h1>
    <p class="subtitle">Fehlende oder geänderte PHP-Klassen mit einem gesicherten Paket vergleichen</p>

<?php
    if (recoveryWasPostTruncated()) {
        recoveryRenderPostTruncatedWarning();
    }

    if (isset($_POST['confirm_file_repair'])) {
        $repairLog = [];
        $extractDir = recoveryResolveTrustedExtractDir($authHash);
        if ($extractDir === null) {
            recoveryRenderAlert('error', 'Bitte erneut hochladen.', 'Kein gültiges Paket-Archiv in der Session');
        } else {
            $payload = recoveryExtractPackageInstructionTars($extractDir, $repairLog);
            if ($payload === null) {
                $body = '<strong>Paket konnte nicht ausgewertet werden.</strong><br>';
                foreach ($repairLog as $line) {
                    $body .= \htmlspecialchars($line) . '<br>';
                }
                recoveryRenderAlert('error', $body, null, true);
            } else {
                $matchingHashes = [];
                $unmatchedScripts = [];
                $choices = $fileChoices($payload, $matchingHashes, $unmatchedScripts);
                $selection = $_POST['repair_files'] ?? [];
                $toRestore = [];
                $syncBootstrap = false;
                if (!\is_array($selection) || $selection === []) {
                    recoveryRenderAlert('warning', 'Keine Datei ausgewählt. Es wurde nichts geändert.');
                    return;
                }
                foreach ($selection as $id) {
                    if (!\is_string($id) || !isset($choices[$id])) {
                        recoveryRenderAlert('warning', 'Die Auswahl ist nicht mehr aktuell. Bitte das Paket erneut analysieren.');
                        return;
                    }
                    $class = $choices[$id]['class'];
                    if ($class === null) {
                        $syncBootstrap = true;
                    } else {
                        $toRestore[$class] = $class;
                    }
                }
                $fileStep = null;
                $copiedClasses = [];
                $copied = recoveryRepairMissingPluginFilesFromPayload(
                    $wcfDir, $payload, \array_values($toRestore), $repairLog, false, $fileStep, $syncBootstrap, $copiedClasses
                );
                $warnings = recoveryClassFileLogWarnings(
                    $db, WCF_N, $payload['package'], $copiedClasses, $matchingHashes ?? []
                );
                if ($matchingHashes === null) {
                    $warnings[] = 'Keine registrierten Dateipfade ermittelt. Das Dateiprotokoll konnte nicht geprüft werden.';
                }
                foreach ($unmatchedScripts as $script) {
                    $warnings[] = 'ACP-Skript im Dateiprotokoll, aber nicht im gewählten Archiv: ' . $script;
                }
                if ($warnings) {
                    $repairLog = \array_merge($repairLog, $warnings);
                }
                $deletedFiles = 0;
                if ($copied !== []) {
                    $deletedFiles = clearCompiledTemplates();
                    recoveryCleanupUploadWorkspace();
                }

                $logBody = 'Kopierte Dateien: <strong>' . \count($copied) . '</strong><br>';
                $logBody .= 'Cache-Dateien gelöscht: <strong>' . (int) $deletedFiles . '</strong><br><br>';
                foreach ($repairLog as $line) {
                    $logBody .= '• ' . \htmlspecialchars($line) . '<br>';
                }
                if ($copied !== []) {
                    $logBody .= '<br>Das Dateiprotokoll bleibt unverändert. Prüfen Sie nach einem abgebrochenen Update auch zusätzliche Dateien und den Paketstand.<br>';
                }
                $logBody .= '<br><strong>Bitte ACP erneut testen.</strong>';
                $complete = !empty($fileStep['complete']);
                recoveryRenderAlert($complete && !$warnings ? 'success' : 'warning', $logBody,
                    $complete ? ($warnings ? 'Dateien kopiert, Dateiprotokoll prüfen' : 'Ausgewählte Dateien kopiert') : 'Dateien nicht vollständig kopiert', true);
                recoveryRenderActionBar([
                    '<a href="' . \htmlspecialchars(recoveryHomeUrl($authHash)) . '" class="button buttonPrimary">' . recoveryFaIcon(16, 'house') . ' Zurück zum Start</a>',
                ]);
            }
        }
    } elseif (isset($_POST['analyze_file_repair']) || recoveryHasUploadedPackageFile()) {
        $packageInput = recoveryResolvePackageInputFromRequest($authHash);
        if (isset($packageInput['error'])) {
            recoveryRenderAlert('error', (string) $packageInput['error']);
        } elseif (empty($packageInput['extractDir'])) {
            recoveryRenderAlert('error', 'Kein Entpack-Verzeichnis.');
        } else {
            $analyzeLog = [];
            $payload = recoveryExtractPackageInstructionTars($packageInput['extractDir'], $analyzeLog);
            if ($payload === null) {
                $body = '<strong>Paket konnte nicht ausgewertet werden.</strong><br>';
                foreach ($analyzeLog as $line) {
                    $body .= \htmlspecialchars($line) . '<br>';
                }
                recoveryRenderAlert('error', $body, null, true);
            } else {
                $matchingHashes = [];
                $unmatchedScripts = [];
                $choices = $fileChoices($payload, $matchingHashes, $unmatchedScripts);
                $analyzeBody = 'Paket <code>' . \htmlspecialchars((string) ($payload['package'] ?? $packageInput['packageIdentifier'] ?? '')) . '</code>'
                    . ' (Anwendungen: <code>' . \htmlspecialchars(\implode(', ', \array_keys($payload['roots']))) . '</code>)<br>';
                foreach ($analyzeLog as $line) {
                    $analyzeBody .= \htmlspecialchars($line) . '<br>';
                }
                recoveryRenderAlert('info', $analyzeBody, 'Analyse', true);
                if ($unmatchedScripts) {
                    $body = 'Diese ACP-Skripte stehen im Dateiprotokoll und fehlen im gewählten Archiv. Prüfen Sie die Paketversion und vergleichen Sie die Einträge mit Ihrer Sicherung. Es wird nichts gelöscht.';
                    foreach ($unmatchedScripts as $script) {
                        $body .= '<br><code>' . \htmlspecialchars($script) . '</code>';
                    }
                    recoveryRenderAlert('warning', $body, 'ACP-Skripte prüfen', true);
                }
                $warnings = [];
                if ($matchingHashes === null) {
                    recoveryRenderAlert('warning', 'Keine registrierten Dateipfade ermittelt. Das Dateiprotokoll konnte nicht geprüft werden.');
                } else {
                    $warnings = recoveryCompareClassFileLogHashes($db, WCF_N, $payload['package'], $matchingHashes);
                }
                if ($warnings) {
                    $body = 'Diese Klassen stimmen mit dem Archiv überein. Vergleichen Sie das Dateiprotokoll mit Ihrer Sicherung.';
                    foreach ($warnings as $warning) {
                        $body .= '<br>' . \htmlspecialchars($warning);
                    }
                    recoveryRenderAlert('warning', $body, 'Dateiprotokoll prüfen', true);
                }
?>
    <form method="POST" action="<?= \htmlspecialchars($fileRepairUrl) ?>">
        <?php recoveryRenderFormModeHiddenFields(RECOVERY_MODE_PACKAGE_FILE_REPAIR, $authHash); ?>
        <input type="hidden" name="extract_dir" value="<?= \htmlspecialchars((string) $packageInput['extractDir']) ?>">
        <input type="hidden" name="confirm_file_repair" value="1">

        <section class="section">
            <header class="sectionHeader">
                <h2 class="sectionTitle">Dateien aus dem Paket wiederherstellen</h2>
                <p class="sectionDescription">Vorhandene Dateien werden nur bei Auswahl überschrieben. Sichern Sie diese vorher. Die Auswahl stellt weder Datenbankinhalte noch die Paketversion wieder her.</p>
            </header>
        <?php if ($choices === []): ?>
            <p>Keine passenden Dateien gefunden. Der Vergleich berücksichtigt fehlende Bootstrap-Klassen, registrierte Klassen dieses Pakets und dessen Bootstrap.</p>
        <?php else: ?>
            <ul class="recovery-step-list">
            <?php foreach ($choices as $id => $choice): ?>
                <li class="recovery-step-list__item">
                    <label class="recovery-checkbox-label">
                        <input type="checkbox" name="repair_files[]" value="<?= $id ?>"<?= $choice['missing'] ? ' checked' : '' ?>>
                        <code><?= \htmlspecialchars($choice['path']) ?></code>
                        <?= $choice['missing'] ? 'fehlt' : 'weicht vom Archiv ab' ?>
                    </label>
                </li>
            <?php endforeach; ?>
            </ul>
        <?php endif; ?>
        </section>

        <?php
        if ($choices !== []) {
            recoveryRenderActionBar([
                '<button type="submit" class="button buttonPrimary">' . recoveryFaIcon(16, 'screwdriver-wrench') . ' Auswahl wiederherstellen und Cache leeren</button>',
            ]);
        }
        ?>
    </form>
<?php
            }
        }
    } else {
        recoveryRenderAlert(
            'warning',
            '<strong>Typisches Symptom:</strong> ACP zeigt <code>ClassNotFoundException</code> für eine Klasse, die im Bootstrap '
            . '(<code>lib/bootstrap/de.*.php</code>) registriert ist, deren <code>.class.php</code> auf dem Server fehlt '
            . '(z.&nbsp;B. nach partiellem Löschen von <code>demoapp/lib/</code>).<br><br>'
            . 'Vergleichen Sie die Installation mit dem gesicherten Paketarchiv. Prüfen Sie die vorausgewählten fehlenden Dateien. '
            . 'Wählen Sie abweichende Dateien nur aus, wenn Sie die lokale Fassung überschreiben möchten.',
            'Wann dieser Modus hilft',
            true
        );

        if ($liveMissing !== []) {
            $missingList = '<ul class="recovery-step-list">';
            foreach ($liveMissing as $cn) {
                $missingList .= '<li><code>' . \htmlspecialchars($cn) . '</code></li>';
            }
            $missingList .= '</ul>';
            recoveryRenderAlert('error', $missingList, 'Aktuell fehlend (Live-Scan)', true);
        } else {
            recoveryRenderAlert('success', 'Live-Scan: keine fehlenden Bootstrap-Klassen gefunden (ACP-Fehler kann andere Ursache haben).');
        }
?>
    <form method="POST" enctype="multipart/form-data" action="<?= \htmlspecialchars($fileRepairUrl) ?>">
        <?php recoveryRenderFormModeHiddenFields(RECOVERY_MODE_PACKAGE_FILE_REPAIR, $authHash); ?>
        <input type="hidden" name="analyze_file_repair" value="1">
        <div class="form-group">
            <label for="package_file">Paket-Archiv (.tar.gz) — z.&nbsp;B. com.example.demoapp_v1.0.17.tar.gz</label>
            <input type="file" name="package_file" id="package_file" accept=".tar,.tar.gz,.tgz" required>
        </div>
        <div class="form-group">
            <label for="file_repair_package_id">Optional Paket-ID</label>
            <input type="text" name="package_identifier" id="file_repair_package_id" placeholder="com.example.demoapp" class="recovery-input--package-id">
        </div>
        <?php
        recoveryRenderActionBar([
            '<button type="submit" class="button buttonPrimary">' . recoveryFaIcon(16, 'magnifying-glass') . ' Paket analysieren & Vorschau</button>',
        ]);
        ?>
    </form>
<?php
    }
}
