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
    "recoveryWizardExecutePlan",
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
    def test_file_pip_defaults_and_different_targets_match_woltlab(self):
        source = (ROOT / "recovery-src/app.php").read_text()
        program = php_recovery_functions(source) + r'''
$meta = parsePackageXml($argv[1] . '/package.xml');
echo json_encode(recoveryDiscoverFileInstructionTarsFromPackageXml($argv[1], $meta), JSON_THROW_ON_ERROR);
'''
        cases = [
            ("", '<instruction type="file"/>', [("files.tar", "wcf")]),
            ("<packageinformation><isapplication>1</isapplication></packageinformation>",
             '<instruction type="file"/>', [("files.tar", "shrinkr")]),
            ("", '<instruction type="file" application="wcf"/>'
                 '<instruction type="file" application="shrinkr"/>'
                 '<instruction type="file" application="shrinkr" path="legacy.tar"/>',
             [("files.tar", "wcf"), ("files.tar", "shrinkr"), ("legacy.tar", "shrinkr")]),
        ]
        for info, instructions, expected in cases:
            with self.subTest(instructions=instructions, info=info), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "package.xml").write_text(
                    '<package xmlns="http://www.woltlab.com" name="com.example.shrinkr">'
                    + info + '<instructions type="install">' + instructions + '</instructions></package>',
                    encoding="utf-8",
                )
                result = subprocess.run(
                    ["php", "-r", program, directory], capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), [dict(tar=tar, target=target) for tar, target in expected])

    def test_file_only_wizard_follows_declared_install_archives(self):
        source = (ROOT / "recovery-src/app.php").read_text()
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory)
            package = fixture / "package"
            package.mkdir()
            (package / "package.xml").write_text(
                '<package xmlns="http://www.woltlab.com" name="com.example.addon">'
                '<instructions type="install"><instruction type="file" application="shrinkr">'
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

            program = r'''
namespace wcf\system\database {
    class Database {
        public function __call(string $name, array $args) {
            throw new \RuntimeException("The file-only test must not use a database");
        }
    }
}
namespace {
''' + php_recovery_functions(source) + r'''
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
$plan = ['files' => true, 'extractDir' => $root . '/package',
    'classes' => ['shrinkr\action\ReportAction'], 'dryRun' => true];
$preview = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect($preview['dryRun'] && $preview['copiedFiles'] === [], 'Preview reports no writes');
expect(scandir($site) === ['.', '..', 'control.txt'], 'Preview keeps the site unchanged');
expect(in_array('[DRY-RUN] [Dateien] WÜRDE kopieren: shrinkr\action\ReportAction', $log, true),
    'Preview recognizes the declared application archive');

$plan['dryRun'] = false;
$result = recoveryWizardExecutePlan($site, $db, 1, $plan, $log);
expect($result['copiedFiles'] === ['lib/action/ReportAction.class.php',
    'lib/bootstrap/com.example.addon.php'], 'Repair copies the declared targets');
expect(file_get_contents($site . '/shrinkr/lib/action/ReportAction.class.php') === 'declared application file',
    'Application file comes from the declared install archive');
expect(file_get_contents($site . '/lib/bootstrap/com.example.addon.php') === 'declared WCF bootstrap',
    'Bootstrap comes from the declared WCF archive');
expect(file_get_contents($site . '/control.txt') === 'keep', 'Unrelated file is untouched');
}
'''
            result = subprocess.run(
                ["php", "-r", program, str(fixture)], capture_output=True, text=True, timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
