"""Exercise Recovery's file-only wizard with local, owned package fixtures."""

import io
import json
import re
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = (
    "recoveryValidateAppDirectoryName",
    "recoveryIsUnsafeArchiveRelativePath",
    "recoveryValidateArchiveFilename",
    "recoverySanitizeExtractedArchive",
    "extractArchive",
    "recoveryExtractUndefinedConstantsFromLog",
    "recoveryExtractPackageInstructionTars",
    "recoveryClassNameToLibRelativePath",
    "recoveryRepairMissingPluginFilesFromPayload",
    "recoveryDiscoverFileInstructionTarsFromPackageXml",
    "recoveryExtractPayloadRootForTar",
    "findFileInExtractDir",
    "parsePackageXml",
    "recoveryGuessApplicationFromPackageIdentifier",
    "recoveryParsePackageMetaFromExtractDir",
    "recoveryFilterFqcnByApplicationPrefix",
    "recoveryDeleteDirectoryRecursive",
    "recoveryWizardFileWarning",
    "recoveryFindOptionsIncInExtractDir",
    "recoveryOptionDefinitions",
    "recoveryMergeOptionsIncFromPackage",
    "recoveryWizardExecutePlan",
    "recoveryBuildWizardRunStepRows",
    "recoveryBuildWizardRunMetricRows",
    "recoveryBuildWizardDoneLastRunSummaryRows",
    "recoveryBuildWizardRunInterpretation",
)


def php_recovery_functions(source):
    """Load selected production functions without starting the web entry point."""
    definitions = []
    for name in FUNCTIONS:
        definition, = re.findall(rf"(?ms)^function {name}\(.*?^\}}", source)
        definitions.append(definition)
    return "\n".join(definitions)


def tar_file(path, name, content):
    with tarfile.open(path, "w") as archive:
        entry = tarfile.TarInfo(name)
        entry.size = len(content)
        archive.addfile(entry, io.BytesIO(content))


class FilePipRepairTests(unittest.TestCase):
    def test_wizard_upload_metadata(self):
        source = (ROOT / 'recovery-src/app.php').read_text()
        wizard = (ROOT / 'recovery-src/lib/Recovery/Modes/recovery_wizard.php').read_text()
        self.assertIn('recoveryParsePackageMetaFromExtractDir(', wizard)
        program = php_recovery_functions(source)
        program += "\necho json_encode(recoveryParsePackageMetaFromExtractDir($argv[1]), JSON_THROW_ON_ERROR);"
        with tempfile.TemporaryDirectory() as directory:
            xml = Path(directory) / 'package.xml'
            for folder, expected in ((None, None), ('', 'demoapp'), ('catalog', 'catalog')):
                with self.subTest(folder=folder):
                    if folder is not None:
                        xml.write_text('<package xmlns="http://www.woltlab.com" name="com.example.demoapp">'
                                       '<packageinformation><isapplication>1</isapplication>'
                                       f'<applicationdirectory>{folder}</applicationdirectory>'
                                       '</packageinformation></package>', encoding='utf-8')
                    result = subprocess.run(['php', '-r', program, directory], capture_output=True,
                                            text=True, timeout=10, check=True)
                    self.assertEqual(json.loads(result.stdout), None if expected is None else
                                     dict(package='com.example.demoapp', applicationDirectory=expected, isApplication=True))

    def test_addon_scope_never_expands_to_a_server_scan(self):
        program = php_recovery_functions((ROOT / "recovery-src/app.php").read_text())
        program += "\necho json_encode(recoveryParsePackageMetaFromExtractDir($argv[1]), JSON_THROW_ON_ERROR);"
        with tempfile.TemporaryDirectory() as directory:
            for targets, expected in (([''], 'wcf'), (['catalog'], 'catalog'), (['one', 'two'], None)):
                with self.subTest(targets=targets):
                    body = ''.join(f'<instruction type="file" application="{target}"/>' for target in targets)
                    (Path(directory) / 'package.xml').write_text(
                        '<package xmlns="http://www.woltlab.com" name="com.example.addon">'
                        f'<instructions type="install">{body}</instructions></package>', encoding='utf-8')
                    result = subprocess.run(['php', '-r', program, directory], capture_output=True,
                                            text=True, timeout=10, check=True)
                    self.assertEqual(json.loads(result.stdout), None if expected is None else
                                     dict(package='com.example.addon', applicationDirectory=expected, isApplication=False))

    def test_file_pip_defaults_and_different_targets_match_woltlab(self):
        source = (ROOT / "recovery-src/app.php").read_text()
        program = php_recovery_functions(source) + r'''
$meta = parsePackageXml($argv[1] . '/package.xml');
echo json_encode(recoveryDiscoverFileInstructionTarsFromPackageXml($argv[1], $meta), JSON_THROW_ON_ERROR);
'''
        cases = [
            ("", '<instruction type="file"/>', [("files.tar", "wcf")]),
            ("<packageinformation><isapplication>1</isapplication></packageinformation>",
             '<instruction type="file"/>', [("files.tar", "demoapp")]),
            ("", '<instruction type="file" application="wcf"/>'
                 '<instruction type="file" application="demoapp"/>'
                 '<instruction type="file" application="demoapp" path="legacy.tar"/>',
             [("files.tar", "wcf"), ("files.tar", "demoapp"), ("legacy.tar", "demoapp")]),
        ]
        for info, instructions, expected in cases:
            with self.subTest(instructions=instructions, info=info), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "package.xml").write_text(
                    '<package xmlns="http://www.woltlab.com" name="com.example.demoapp">'
                    + info + '<instructions type="install">' + instructions + '</instructions></package>',
                    encoding="utf-8",
                )
                result = subprocess.run(
                    ["php", "-r", program, directory], capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), [dict(tar=tar, target=target) for tar, target in expected])

    def test_options_preview_uses_only_the_global_target(self):
        source = (ROOT / 'recovery-src/app.php').read_text()
        program = r'''
namespace wcf\system\database { class Database {} }
namespace {
''' + php_recovery_functions(source) + r'''
$log = [];
$plan = ['restoreOptionsInc' => true, 'dryRun' => true, 'extractDir' => $argv[1]];
$result = recoveryWizardExecutePlan($argv[2], new \wcf\system\database\Database(), 1, $plan, $log);
$rows = recoveryBuildWizardRunStepRows($result, $plan);
foreach ($rows as $row) {
    if ($row['icon'] === 'file-code') {
        echo json_encode([$result['optionsIncMerged'], $row['detail'], recoveryWizardFileWarning($result, $plan)], JSON_THROW_ON_ERROR);
    }
}
}
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / 'site'
            site.mkdir()
            target = site / 'options.inc.php'
            original = b"<?php\n// unchanged\n"
            target.write_bytes(original)
            valid = b"<?php\nif (!\\defined('EXAMPLE_OPTION')) \\define('EXAMPLE_OPTION', 42);\n"
            package = root / 'package'
            package.mkdir()
            descriptor = package / 'package.xml'

            def preview():
                done = subprocess.run(['php', '-r', program, str(package), str(site)],
                                      capture_output=True, text=True, timeout=20)
                self.assertEqual(done.returncode, 0, done.stderr)
                merged, detail, warning = json.loads(done.stdout)
                self.assertFalse(merged)
                self.assertNotIn('angehängt', detail)
                self.assertEqual(list(site.iterdir()), [target])
                self.assertEqual(target.read_bytes(), original)
                self.assertEqual(list(package.glob('_recovery_options_*')), [])
                self.assertEqual(warning, 'Keine' in detail)
                return detail

            direct = package / 'options.inc.php'
            direct.write_bytes(valid)
            self.assertIn('Paketstamm', preview())
            direct.unlink()
            files = package / 'files'
            files.mkdir()
            (files / 'options.inc.php').write_bytes(valid)
            self.assertIn('files/', preview())
            direct.write_bytes(valid)
            self.assertIn('mehrere', preview())
            descriptor.write_text('<invalid name="demo"/>')
            self.assertIn('Keine eindeutige', preview())
            direct.unlink()
            (files / 'options.inc.php').unlink()
            apps = '<instruction type="file" application="demoapp">app.tar</instruction>'
            wcf = '<instruction type="file" application="wcf">core.tar</instruction>'

            def declare(items):
                descriptor.write_text('<package name="com.example.addon" xmlns="http://www.woltlab.com">'
                                      '<instructions type="install">' + items + '</instructions>'
                                      '<instructions type="update" fromversion="1.0.0">' + wcf +
                                      '</instructions></package>', encoding='utf-8')

            tar_file(package / 'app.tar', 'options.inc.php', b'app')
            tar_file(package / 'core.tar', 'options.inc.php', valid)
            declare(apps + wcf)
            direct.write_bytes(valid)
            self.assertIn('mehrere', preview())
            direct.unlink()
            for _ in range(2):
                self.assertIn('core.tar', preview())
            declare(apps)
            tar_file(package / 'files_wcf.tar', 'options.inc.php', b'undeclared')
            self.assertIn('Keine', preview())
            declare(apps + wcf + '<instruction type="file" application="wcf">other.tar</instruction>')
            tar_file(package / 'other.tar', 'options.inc.php', b'other')
            self.assertIn('mehrere', preview())

    def test_option_definitions_and_failed_replacement(self):
        source = (ROOT / 'recovery-src/app.php').read_text()
        functions = php_recovery_functions(source)
        program = r'''
$log = [];
$ok = recoveryMergeOptionsIncFromPackage($argv[1], $argv[2], $log);
echo json_encode($ok);
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'options.inc.php'
            original = b"<?php\n// existing settings\n"
            path.write_bytes(original)
            snippet = root / 'source.php'

            def merge(code=functions):
                done = subprocess.run(['php', '-r', code + program, str(snippet), str(root)],
                                      capture_output=True, text=True, timeout=20)
                self.assertEqual(done.returncode, 0, done.stderr)
                return json.loads(done.stdout)

            for text in ['<?php // empty', '<?php echo 42;', '<?php invalid syntax',
                         r"<?php if (!\defined('DEMO_A')) \define('DEMO_B', 42);"]:
                snippet.write_text(text, encoding='utf-8')
                self.assertFalse(merge())
                self.assertEqual(path.read_bytes(), original)
                self.assertFalse(list(root.glob('*.recovery-backup-*')))
            snippet.write_text(r'''<?php
/** generated */
if (!\defined('DEMO_NUMBER')) \define('DEMO_NUMBER', -12);
if (!\defined('DEMO_TEXT')) \define('DEMO_TEXT', 'It\'s ready; now');
if (!\defined('WCF_OPTION_INC_PHP_SUCCESS')) \define('WCF_OPTION_INC_PHP_SUCCESS', true);
''', encoding='utf-8')
            path.write_bytes(original + b'?>')
            self.assertFalse(merge())
            self.assertEqual(path.read_bytes(), original + b'?>')
            self.assertFalse(list(root.glob('*.recovery-backup-*')))
            path.write_bytes(original)
            failure = functions.replace(r'@\rename($temp, $target)', 'false')
            self.assertNotEqual(failure, functions)
            self.assertFalse(merge(failure))
            self.assertEqual(path.read_bytes(), original)
            self.assertFalse(list(root.glob('*.tmp-*')))
            self.assertTrue(merge())
            merged = path.read_bytes()
            self.assertTrue(merged.startswith(original))
            self.assertIn(b"'DEMO_NUMBER', -12", merged)
            self.assertIn(b"It\\'s ready; now", merged)
            self.assertNotIn(b'WCF_OPTION_INC_PHP_SUCCESS', merged)
            self.assertEqual(merged.count(b'<?php'), 1)
            backups = set(root.glob('*.recovery-backup-*'))
            self.assertTrue(merge())
            self.assertEqual(path.read_bytes(), merged)
            self.assertEqual(set(root.glob('*.recovery-backup-*')), backups)
            snippet.write_text(r"<?php if (!\defined('DEMO_TWO')) \define('DEMO_TWO', true);")
            self.assertTrue(merge())
            self.assertTrue(path.read_bytes().startswith(merged))
            self.assertIn(b"'DEMO_TWO', true", path.read_bytes())
            self.assertIn(original, [p.read_bytes() for p in root.glob('*.recovery-backup-*')])

    def test_file_only_wizard_follows_declared_install_archives(self):
        source = (ROOT / "recovery-src/app.php").read_text()
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory)
            package = fixture / "package"
            package.mkdir()
            (package / "package.xml").write_text(
                '<package xmlns="http://www.woltlab.com" name="com.example.addon">'
                '<instructions type="install"><instruction type="file" application="demoapp">'
                'app-assets.tar</instruction></instructions>'
                '<instructions type="update" fromversion="1.0.0"><instruction type="file">'
                'update-only.tar</instruction></instructions>'
                '<instructions type="install"><instruction type="file" application="wcf">'
                'wcf-assets.tar</instruction></instructions></package>',
                encoding="utf-8",
            )
            cls = "lib/action/ReportAction.class.php"
            bootstrap = "lib/bootstrap/com.example.addon.php"
            tar_file(package / "app-assets.tar", cls, b"declared application file")
            tar_file(package / "wcf-assets.tar", bootstrap, b"declared WCF bootstrap")
            tar_file(package / "files.tar", cls, b"unused default archive")
            tar_file(package / "files_wcf.tar", bootstrap, b"unused default archive")
            tar_file(package / "update-only.tar", cls, b"not an install instruction")

            ui = (ROOT / "recovery-src/lib/Recovery/Ui/RecoveryUi.php").read_text()
            alert, = re.findall(r"(?ms)^function recoveryRenderWizardCompletionAlert\(.*?^\}", ui)
            program = r'''
namespace wcf\system\database {
    class Database {
        public function __call(string $name, array $args) {
            throw new \RuntimeException("The file-only test must not use a database");
        }
    }
}
namespace {
''' + php_recovery_functions(source) + alert + r'''
function recoveryRenderAlert($type, $body, $title, $html) { echo $type . "|" . $title . "|" . $body; }
function expect(bool $ok, string $test): void {
    if (!$ok) {
        throw new RuntimeException($test);
    }
}
$root = $argv[1];
$site = $root . '/site';
mkdir($site);
file_put_contents($site . '/control.txt', 'keep');
$db = new \wcf\system\database\Database();
$log = [];
$meta = recoveryParsePackageMetaFromExtractDir($root . '/package');
expect($meta['applicationDirectory'] === 'demoapp' && !$meta['isApplication'], 'Addon targets its declared application');
$classes = recoveryFilterFqcnByApplicationPrefix(['demoapp\action\ReportAction', 'other\action\Unrelated'], $meta['applicationDirectory']);
expect($classes === ['demoapp\action\ReportAction'], 'Only the chosen application is diagnosed');
$classes[] = 'demoapp\action\AbsentAction';
$classes[] = 'other\action\Unrelated';
$plan = ['files' => true, 'extractDir' => $root . '/package',
    'classes' => $classes, 'dryRun' => true];
$preview = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect($preview['dryRun'] && $preview['copiedFiles'] === [], 'Preview reports no writes');
expect(scandir($site) === ['.', '..', 'control.txt'], 'Preview keeps the site unchanged');
expect(in_array('[DRY-RUN] [Dateien] WÜRDE kopieren: demoapp\action\ReportAction', $log, true),
    'Preview recognizes the declared application archive');

expect(!in_array('[DRY-RUN] [Dateien] WÜRDE kopieren: demoapp\action\AbsentAction', $log, true),
    'No copy announced for an absent class');
expect(in_array('Im Paket nicht gefunden: lib/action/AbsentAction.class.php', $log, true),
    'The preview explains missing files');
expect(in_array('Kein Paket-Root für: other\action\Unrelated', $log, true),
    'The preview explains absent application roots');
expect(in_array('[DRY-RUN] [Dateien] WÜRDE synchronisieren: lib/bootstrap/com.example.addon.php', $log, true),
    'The preview lists the package bootstrap');
$plan['dryRun'] = false;
$result = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect($result['copiedFiles'] === ['lib/action/ReportAction.class.php',
    'lib/bootstrap/com.example.addon.php'], 'Repair copies the declared targets');
expect(file_get_contents($site . '/demoapp/lib/action/ReportAction.class.php') === 'declared application file',
    'Application file comes from the declared install archive');
expect(file_get_contents($site . '/lib/bootstrap/com.example.addon.php') === 'declared WCF bootstrap',
    'Bootstrap comes from the declared WCF archive');
function fileRow(array $result, array $plan): array {
    foreach (recoveryBuildWizardRunStepRows($result, $plan) as $row) {
        if ($row['icon'] === 'file-arrow-up') return $row;
    }
    throw new RuntimeException('Missing file step');
}
expect(fileRow($result, $plan)['status'] === 'warn', 'One class plus bootstrap cannot satisfy three requests');
expect(str_contains(fileRow($preview, $plan)['detail'], '1 von 3 Klassen im Archiv'), 'Preview counts available classes');
expect(recoveryBuildWizardRunMetricRows($result)[0]['badge'] === 'badgeYellow', 'Partial copy metric');
expect(str_contains(recoveryBuildWizardDoneLastRunSummaryRows($result)[1]['hint'], '1 von 3'), 'Partial final summary');
expect(str_contains(implode(' ', recoveryBuildWizardRunInterpretation($result, $plan)), '1 von 3'), 'Partial interpretation');
$plan['classes'] = [$classes[1]];
$only = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect(count($only['copiedFiles']) === 1 && fileRow($only, $plan)['status'] === 'warn', 'Bootstrap alone is insufficient');
$plan['classes'] = [$classes[0]];
$full = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
foreach (['run', 'done'] as $phase) {
    ob_start();
    recoveryRenderWizardCompletionAlert($phase, true, false, fileWarning: !$preview['fileStep']['complete']);
    $alert = ob_get_clean();
    expect(str_starts_with($alert, 'warning|Dry-Run') && str_contains($alert, 'unvollständig'), 'Incomplete preview: ' . $phase);
    foreach ([$result, $only, $full] as $run) {
        ob_start();
        recoveryRenderWizardCompletionAlert($phase, false, false, true, fileWarning: !$run['fileStep']['complete']);
        expect(str_starts_with(ob_get_clean(), $run === $full ? 'success|' : 'warning|'), 'Completion alert: ' . $phase);
    }
}
expect(fileRow($full, $plan)['status'] === 'ok', 'Complete repair');
$target = $site . '/lib/bootstrap/com.example.addon.php';
unlink($target);
mkdir($target);
$failed = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect(fileRow($failed, $plan)['status'] === 'warn', 'Bootstrap write failure');
unset($plan['extractDir']);
$missing = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect(fileRow($missing, $plan)['status'] === 'warn', 'No archive');
expect(file_get_contents($site . '/control.txt') === 'keep', 'Unrelated file is untouched');
}
'''
            result = subprocess.run(
                ["php", "-r", program, str(fixture)], capture_output=True, text=True, timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
