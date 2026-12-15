"""Exercise Recovery's file-only wizard with local, owned package fixtures."""

import io
import itertools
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
    "recoveryCollectBootstrapReferencedClasses",
    "recoveryUnmatchedAcpScripts",
    "recoveryFileRepairChoices",
    "recoveryClassFileLogWarnings",
    "recoveryCompareClassFileLogHashes",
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
    def test_mixed_case_namespace_in_bootstrap_and_registered_paths(self):
        source = (ROOT / 'recovery-src/app.php').read_text()
        name = r'demo\system\gridView\admin\ExampleGridView'
        relative = 'lib/system/gridView/admin/ExampleGridView.class.php'
        program = php_recovery_functions(source) + r'''
[$file, $root, $class, $relative] = $argv;
$payload = ['package'=>'com.example.demo', 'roots'=>['demo'=>$root.'/package']];
$logged = ['demo/'.$relative];
$matching = [];
$changed = recoveryFileRepairChoices($root, $payload, [], $logged, $matching);
$unowned = recoveryFileRepairChoices($root, $payload, [], []);
$invalid = [];
foreach (['Demo\system\Example', 'demo\..\Example', 'demo\sys/tem\Example', "demo\\system\\Example\n"] as $bad) {
    $invalid[] = recoveryClassNameToLibRelativePath($bad);
}
echo json_encode([recoveryClassNameToLibRelativePath($class),
    recoveryCollectBootstrapReferencedClasses($root), array_values($changed),
    $unowned, $invalid]);
'''
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            bootstrap = root / 'lib/bootstrap/demo.php'
            bootstrap.parent.mkdir(parents=True)
            bootstrap.write_text('<?php return [\\' + name + '::class, ' + name + '::class];')
            for directory, value in [('demo', 'changed'), ('package', 'original')]:
                path = root / directory / relative
                path.parent.mkdir(parents=True)
                path.write_text(value)
            result = subprocess.run(['php', '-r', program, folder, name, relative],
                                    capture_output=True, check=True, text=True, timeout=10)
        mapping, classes, choices, unowned, invalid = json.loads(result.stdout)
        self.assertEqual(mapping, {'application': 'demo', 'relative': relative})
        self.assertEqual(classes, [name])
        self.assertEqual(choices, [{'class': name, 'path': 'demo/' + relative, 'missing': False}])
        self.assertEqual(unowned, [])
        self.assertEqual(invalid, [None] * 4)

    def test_explicit_file_repair_selection(self):
        source = (ROOT / 'recovery-src/app.php').read_text()
        mode = ROOT / 'recovery-src/lib/Recovery/Modes/package_file_repair.php'
        program = php_recovery_functions(source) + r'''
define('WCF_DIR', $argv[1].'/site/');
define('WCF_N', 1);
define('RECOVERY_MODE_PACKAGE_FILE_REPAIR', 'files');
$mode='files'; $authHash=''; $effects=[]; $alerts=[]; $messages=[];
$db=new class {
    private array $rows=[];
    function prepareStatement($sql){
        if (!str_contains($sql, 'SELECT application, filename, sha256 FROM wcf1_package_installation_file_log WHERE packageID = ?')) {
            throw new Exception('Unexpected query');
        }
        return $this;
    }
    function execute($args){
        if ($args !== [2]) throw new Exception('Unexpected package');
        $state=$_POST['log_state'] ?? 'match';
        if ($state==='unavailable') throw new Exception('private database details');
        $hash=hash('sha256', $state==='changed' ? 'changed' : 'original', true);
        $this->rows=[['application'=>'other','filename'=>'lib/Existing.class.php','sha256'=>hash('sha256','original',true)]];
        $this->rows[]=['application'=>'demo','filename'=>'lib/Identical.class.php','sha256'=>hash('sha256',$state==='other_changed' ? 'stale' : 'same',true)];
        if ($state==='duplicate') $this->rows[]=['application'=>'demo','filename'=>'lib/Existing.class.php','sha256'=>$hash];
        if ($state!=='missing') {
            $this->rows[]=['application'=>'demo','filename'=>'lib/Existing.class.php','sha256'=>$state==='invalid' ? 'bad' : $hash];
        }
    }
    function fetchArray(){return array_shift($this->rows);}
};
function recoveryBuildModeUrl(...$args){return '';}
function recoveryHomeUrl(...$args){return '';}
function recoveryWasPostTruncated(){return false;}
function recoveryFindMissingBootstrapClasses($site){return ['demo\Missing'];}
function recoveryResolveTrustedExtractDir($auth){return $GLOBALS['argv'][1].'/package';}
function recoveryResolvePackageInputFromRequest($auth){return ['extractDir'=>recoveryResolveTrustedExtractDir($auth)];}
function recoveryLookupPackageInDatabase($db,$name){return ['packageID'=>2,'package'=>$name];}
function recoveryLoadPackageFileLogPaths(...$args){return !empty($_POST['no_paths']) ? [] : array_merge(['demo/lib/Existing.class.php','demo/lib/Identical.class.php'], $_POST['extra_paths'] ?? []);}
function recoveryRenderFormModeHiddenFields(...$args){}
function recoveryGetSetupAssets(){return ['usesCompiledAcpStyle'=>$GLOBALS['argv'][4]==='native'];}
require dirname($argv[2]).'/../Ui/RecoveryIcons.php';
require dirname($argv[2]).'/../Ui/RecoveryUi.php';
function clearCompiledTemplates(){$GLOBALS['effects'][]='cache';return 0;}
function recoveryEnsureOptionConstantFallbacks(...$args){$GLOBALS['effects'][]='options';}
function recoveryCleanupUploadWorkspace(){$GLOBALS['effects'][]='clean';}
$_POST=json_decode($argv[3],true,flags:JSON_THROW_ON_ERROR);
ob_start();
include $argv[2];
$html=ob_get_clean();
$document=new DOMDocument();
$document->loadHTML('<meta charset="utf-8">'.$html, LIBXML_NONET | LIBXML_NOERROR);
foreach ((new DOMXPath($document))->query('//*[@role="status"]') as $alert) {
    $alerts[] = $alert->getAttribute('class');
    $messages[] = $alert->textContent;
}
echo json_encode(compact('html','alerts','effects','messages'),JSON_THROW_ON_ERROR);
'''
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'package'
            package.mkdir()
            lib = root / 'site/demo/lib'
            lib.mkdir(parents=True)
            existing = lib / 'Existing.class.php'
            existing.write_bytes(b'changed')
            (lib / 'Identical.class.php').write_bytes(b'same')
            (lib / 'Other.class.php').write_bytes(b'not owned')
            (package / 'package.xml').write_text(
                '<package xmlns="http://www.woltlab.com" name="com.example.demo">'
                '<instructions type="install"><instruction type="file" application="demo"/>'
                '<instruction type="file" application="wcf">core.tar</instruction></instructions></package>')
            with tarfile.open(package / 'files.tar', 'w') as archive:
                for name, body in [('Missing', b'missing'), ('Existing', b'original'),
                                   ('Identical', b'same'), ('Other', b'foreign')]:
                    entry = tarfile.TarInfo(f'lib/{name}.class.php')
                    entry.size = len(body)
                    archive.addfile(entry, io.BytesIO(body))
            tar_file(package / 'core.tar', 'lib/bootstrap/com.example.demo.php', b'bootstrap')
            bootstrap = root / 'site/lib/bootstrap/com.example.demo.php'

            def submit(fail_copy=False, style='native', **fields):
                args = ['php']
                code = program
                if fail_copy:
                    args.extend(['-d', 'disable_functions=copy'])
                    code += 'function copy($src, $dest) {return false;}'
                result = subprocess.run([*args, '-r', code, folder, str(mode), json.dumps(fields), style],
                                        text=True, capture_output=True, check=True, timeout=10)
                return json.loads(result.stdout)

            empty = submit(confirm_file_repair=1)
            self.assertEqual(empty['effects'], [])
            self.assertFalse((lib / 'Missing.class.php').exists())
            self.assertFalse(bootstrap.exists())
            html = submit(analyze_file_repair=1)['html']
            self.assertNotIn('Other.class.php', html)
            self.assertNotIn('Identical.class.php', html)
            choice_pattern = re.compile(r'name="repair_files\[\]" value="([a-f0-9]+)"([^>]*)>\s*<code>([^<]+)')
            choices = choice_pattern.findall(html)
            self.assertEqual(len(choices), 3)
            changed, = [c for c in choices if 'Existing.class.php' in c[2]]
            self.assertNotIn('checked', changed[1])
            missing, = [c for c in choices if 'Missing.class.php' in c[2]]
            existing.write_bytes(b'updated')
            stale = submit(confirm_file_repair=1, repair_files=[missing[0], changed[0]])
            self.assertEqual(stale['effects'], [])
            self.assertFalse((lib / 'Missing.class.php').exists())
            existing.write_bytes(b'changed')
            failed = submit(fail_copy=True, confirm_file_repair=1, repair_files=[changed[0]])
            self.assertEqual(failed['alerts'], ['warning'])
            self.assertEqual(failed['effects'], [])
            self.assertEqual(existing.read_bytes(), b'changed')
            for state in ('changed', 'missing', 'invalid', 'unavailable', 'duplicate'):
                with self.subTest(state=state):
                    existing.write_bytes(b'changed')
                    result = submit(confirm_file_repair=1, repair_files=[changed[0]], log_state=state)
                    self.assertEqual(existing.read_bytes(), b'original')
                    self.assertEqual(result['alerts'], ['warning'])
                    message, = result['messages']
                    self.assertIn('demo/lib/Existing.class.php', message)
                    self.assertIn('Dateiprotokoll', message)
                    self.assertIn('abweichend' if state == 'changed' else 'nicht prüfbar', message)
                    self.assertNotIn('private database details', message)
            # The confirmation must retain the script warning even after a successful copy.
            for style, state in itertools.product(('native', 'standalone'), ('match', 'changed')):
                with self.subTest(remaining_script=state, style=style):
                    existing.write_bytes(b'changed')
                    paths = ['demo/acp/partial.php', 'demo/acp/partial.php', 'other/acp/foreign.php']
                    result = submit(confirm_file_repair=1, repair_files=[changed[0]],
                                    log_state=state, extra_paths=paths, style=style)
                    self.assertEqual(existing.read_bytes(), b'original')
                    expected = 'warning' if style == 'native' else 'recovery-alert recovery-alert--warning'
                    self.assertEqual(result['alerts'], [expected])
                    message, = result['messages']
                    self.assertIn('Dateien kopiert, Dateiprotokoll prüfen', message)
                    self.assertIn('Zurück zum Start', result['html'])
                    self.assertEqual(message.count(paths[0]), 1)
                    self.assertNotIn(paths[2], message)
                    self.assertEqual('abweichend' in message, state == 'changed')
            existing.write_bytes(b'changed')
            other = submit(confirm_file_repair=1, repair_files=[changed[0]], log_state='other_changed')
            self.assertEqual(other['alerts'], ['warning'])
            self.assertIn('demo/lib/Identical.class.php', other['messages'][0])
            self.assertEqual((lib / 'Identical.class.php').read_bytes(), b'same')
            existing.write_bytes(b'changed')
            repaired = submit(confirm_file_repair=1, repair_files=[changed[0]])
            self.assertEqual(repaired['alerts'], ['success'])
            self.assertEqual(repaired['effects'], ['cache', 'clean'])
            self.assertEqual(existing.read_bytes(), b'original')
            self.assertFalse(bootstrap.exists())
            self.assertFalse((lib / 'Missing.class.php').exists())
            self.assertEqual((lib / 'Other.class.php').read_bytes(), b'not owned')
            boot, = [c for c in choices if 'bootstrap/' in c[2]]
            self.assertEqual(submit(confirm_file_repair=1, repair_files=[boot[0]])['alerts'], ['success'])
            self.assertEqual(bootstrap.read_bytes(), b'bootstrap')

            unverified = submit(analyze_file_repair=1, no_paths=1)
            self.assertEqual(unverified['effects'], [])
            self.assertEqual(unverified['alerts'], ['info', 'warning'])
            self.assertIn('Dateiprotokoll', unverified['messages'][-1])

            # A second analysis must still reveal an interrupted update's stale log.
            (lib / 'Missing.class.php').write_bytes(b'missing')
            # A registered class may disappear even when the bootstrap never loads it.
            existing.unlink()
            self.assertNotIn('Existing.class.php', submit(analyze_file_repair=1, no_paths=1)['html'])
            missing_html = submit(analyze_file_repair=1)['html']
            self.assertIn('demo/lib/Existing.class.php', missing_html)
            (absent, attributes, path), = choice_pattern.findall(missing_html)
            self.assertEqual(path, 'demo/lib/Existing.class.php')
            self.assertIn('checked', attributes)
            self.assertFalse(existing.exists())
            existing.write_bytes(b'newer')
            stale_missing = submit(confirm_file_repair=1, repair_files=[absent])
            self.assertEqual(stale_missing['effects'], [])
            self.assertEqual(existing.read_bytes(), b'newer')
            existing.unlink()
            restored = submit(confirm_file_repair=1, repair_files=[absent])
            self.assertEqual(restored['alerts'], ['success'])
            self.assertEqual(existing.read_bytes(), b'original')

            # A failed file step can register a new ACP script alongside a changed class.
            paths = ['demo/acp/partial.php', 'demo/acp/partial.php', 'other/acp/foreign.php',
                     'demo/acp/../invalid.php', 'demo/acp/example.css', 'demo/config.inc.php']
            for state in ('match', 'changed'):
                with self.subTest(extra_script=state):
                    check = submit(analyze_file_repair=1, log_state=state, extra_paths=paths)
                    self.assertEqual(check['effects'], [])
                    self.assertNotIn('name="repair_files[]"', check['html'])
                    messages = ''.join(check['messages'])
                    self.assertEqual(messages.count('demo/acp/partial.php'), 1)
                    self.assertIn('warning', check['alerts'])
                    self.assertEqual('abweichend' in messages, state == 'changed')
                    for excluded in paths[2:]:
                        self.assertNotIn(excluded, messages)
            with tarfile.open(package / 'files.tar', 'a') as archive:
                archive.addfile(tarfile.TarInfo('acp/partial.php'))
            self.assertEqual(submit(analyze_file_repair=1, extra_paths=paths)['alerts'], ['info'])

            for state in ('match', 'changed', 'missing', 'invalid', 'unavailable', 'duplicate'):
                with self.subTest(preview=state):
                    preview = submit(analyze_file_repair=1, log_state=state)
                    self.assertEqual(preview['effects'], [])
                    self.assertNotIn('name="repair_files[]"', preview['html'])
                    self.assertEqual(existing.read_bytes(), b'original')
                    self.assertEqual(preview['alerts'], ['info'] if state == 'match' else ['info', 'warning'])
                    if state != 'match':
                        warning = preview['messages'][-1]
                        self.assertIn('demo/lib/Existing.class.php', warning)
                        self.assertIn('abweichend' if state == 'changed' else 'nicht prüfbar', warning)
                        self.assertNotIn('private database details', warning)
                        self.assertNotIn('Other.class.php', warning)
                        self.assertNotIn('bootstrap/', warning)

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
