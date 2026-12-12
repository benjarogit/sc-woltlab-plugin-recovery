"""Render both entry forms without booting a suite or running an uninstall."""
import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "recovery-src"


class PackageSelectionTests(unittest.TestCase):
    def setUp(self):
        source = (ROOT / "app.php").read_text()
        names = ("recoveryWasPostTruncated", "recoveryHasUploadedPackageFile",
                 "recoveryRenderFileInput", "recoveryWizardAcceptsPlanArchive", "recoveryResolveTrustedExtractDir", "recoveryResolveUninstallStep", "recoveryUninstallShouldShowInputForm",
                 "recoveryRenderAcpRecoveredGuidance")
        self.php = "\n".join(re.findall(rf"(?ms)^function {name}\(.*?^\}}", source)[0] for name in names)
        self.php += r"""
const RECOVERY_MODE_PLUGIN_UNINSTALL = 2, RECOVERY_MODE_SYSTEM_CHECK = 3, WCF_N = 1;
function recoveryBuildModeUrl($mode, $auth, $params = []) { return '/mode?' . http_build_query(['mode'=>$mode] + $params); }
function recoveryFaIcon(...$args) { return ''; }
function recoveryLoadPackageContext($auth) { return ['packageIdentifier'=>'org.example.previous', 'extractDir'=>getcwd()]; }
function recoveryUsesNativeAcpUi() { return $GLOBALS['native']; }
function recoveryRenderWizardPhaseSteps(...$args) {}
function recoveryRenderBrokenApplicationsAlert(...$args) {}
function recoveryRenderBackupStepHero(...$args) {}
function recoveryRenderFormModeHiddenFields(...$args) {}
$_SERVER['REQUEST_METHOD'] = 'GET';
$mode = RECOVERY_MODE_PLUGIN_UNINSTALL;
$authHash = 'fixture';
$db = null;
"""

    def render(self, code):
        return subprocess.run(['php', '-r', self.php + code], cwd=ROOT, text=True,
                              capture_output=True, check=True, timeout=10).stdout

    def test_acp_followup_has_no_preselected_package(self):
        html = self.render("recoveryRenderAcpRecoveredGuidance([], '/acp/', '/choose', 'fixture');")
        self.assertIn('href="/choose"', html)
        self.assertNotIn('package_identifier', html)

    def test_new_analysis_is_blank_even_with_prior_session(self):
        for native in ('true', 'false'):
            with self.subTest(native=native):
                html = self.render("$native = " + native + "; require 'lib/Recovery/Modes/plugin_uninstall.php';")
                self.assertIn('name="package_identifier"', html)
                self.assertIn('name="package_file"', html)
                self.assertNotIn('org.example.previous', html)
                self.assertNotRegex(html, r'name="package_identifier"[^>]*value="[^"]+"')

    def test_emergency_banner_never_guesses_a_package_from_log_classes(self):
        html = self.render(r"""
const RECOVERY_MODE_RECOVERY_WIZARD = 4, WCF_DIR = '.';
$mode = RECOVERY_MODE_RECOVERY_WIZARD;
function recoveryHomeUrl($auth) { return '/'; }
function recoverySessionGetEmergencyFixed($auth) { return true; }
function recoveryExtractMissingClassesFromLog($root) { return ['demoapp\\system\\Example']; }
function recoveryRenderAlert($level, $html, ...$args) { echo $html; exit; }
require 'lib/Recovery/Modes/recovery_wizard.php';
""")
        self.assertIn('href="/mode?mode=2"', html)
        self.assertNotIn('package_identifier', html)

    def test_only_matching_package_reuses_the_session_archive(self):
        result = self.render("""
echo recoveryResolveTrustedExtractDir('fixture', 'org.example.previous') === getcwd() ? 'same' : 'missing';
echo recoveryResolveTrustedExtractDir('fixture', 'com.example.other') === null ? 'different' : 'reused';
""")
        self.assertEqual('samedifferent', result)

    def test_plan_uses_current_wizard_instead_of_previous_session_package(self):
        for label, expected in (('', 'empty'), ('com.example.chosen', 'com.example.chosen')):
            with self.subTest(label=label):
                html = self.render("""
const RECOVERY_MODE_RECOVERY_WIZARD = 4, WCF_DIR = '.';
$mode = RECOVERY_MODE_RECOVERY_WIZARD;
$_GET['wizard_phase'] = 'plan';
function recoveryHomeUrl($auth) { return '/'; }
function recoverySessionGetEmergencyFixed($auth) { return null; }
function recoveryWizardLoadState($auth) {
    return ['packageLabel'=>'%s', 'fullServerScan'=>%s];
}
function recoveryBuildSystemDiagnosis(...$args) { return ['missingBootstrapClasses'=>[]]; }
function recoveryWizardSaveState(...$args) {}
function recoveryResolveWizardExtractDir($auth) { return null; }
function recoveryBuildWizardRecommendations($diag, $id) { echo $id ?? 'empty'; exit; }
require 'lib/Recovery/Modes/recovery_wizard.php';
""" % (label, 'false' if label else 'true'))
                self.assertEqual(expected, html.strip())

    def test_late_upload_is_checked_before_the_plan_runs(self):
        for label, scope, app, expected in (
            ('com.example.demo', 'demo', False, 'files'),
            ('com.example.demo', 'demo', True, 'app'),
            ('com.example.demo', 'other', False, 'stop'),
            ('com.example.other', 'demo', False, 'stop'),
            ('', '', False, 'files'),
        ):
            with self.subTest(label=label, scope=scope, app=app):
                html = self.render("""
const RECOVERY_MODE_RECOVERY_WIZARD = 4, WCF_DIR = '.';
$mode = RECOVERY_MODE_RECOVERY_WIZARD;
$_POST = ['wizard_phase'=>'run', 'wizard_execute'=>1, 'do_disable_application'=>1];
$_FILES['package_file'] = ['error'=>UPLOAD_ERR_OK];
function recoveryHomeUrl($auth) { return '/'; }
function recoverySessionGetEmergencyFixed($auth) { return null; }
function recoveryWizardLoadState($auth) {
    return ['packageLabel'=>'%s', 'scopeApplication'=>'%s', 'isApplication'=>%s, 'fullServerScan'=>%s];
}
function recoveryHandlePackageUpload($file) { return ['ok'=>true,'extractDir'=>'demo','packageIdentifier'=>'com.example.demo']; }
function recoveryParsePackageMetaFromExtractDir($path) { return ['package'=>'com.example.demo','applicationDirectory'=>'demo','isApplication'=>%s]; }
function recoveryStorePackageContext(...$args) {}
function recoveryWizardSaveState(...$args) {}
function recoveryResolveWizardExtractDir($auth) { return 'demo'; }
function recoveryRenderAlert($level, $html, ...$args) { echo 'stop'; exit; }
function recoveryWizardExecutePlan($root, $db, $n, $plan, $log) {
    echo $plan['disableApplication'] ? 'app' : 'files';
    exit;
}
require 'lib/Recovery/Modes/recovery_wizard.php';
""" % (label, scope, str(app).lower(), str(not label).lower(), str(app).lower()))
                self.assertEqual(expected, html.strip())

    def test_failed_upload_stops_before_execution(self):
        for error in ('UPLOAD_ERR_PARTIAL', 'UPLOAD_ERR_INI_SIZE'):
            output = self.render("""
const RECOVERY_MODE_RECOVERY_WIZARD = 4, WCF_DIR = '.';
$mode = RECOVERY_MODE_RECOVERY_WIZARD;
$_POST = ['wizard_phase'=>'run', 'wizard_execute'=>1];
$_FILES['package_file'] = ['error'=>%s];
function recoveryHomeUrl($auth) { return '/'; }
function recoverySessionGetEmergencyFixed($auth) { return null; }
function recoveryRenderAlert($level, $html, ...$args) { echo $level; }
function recoveryWizardLoadState($auth) { echo 'unexpected'; exit; }
require 'lib/Recovery/Modes/recovery_wizard.php';
""" % error)
            self.assertIn('error', output)
            self.assertNotIn('unexpected', output)

    def test_plan_upload_belongs_to_the_submitted_form(self):
        for native in ('true', 'false'):
            for archive in ('null', "'selected'"):
                with self.subTest(native=native, archive=archive):
                    html = self.render("""
const RECOVERY_MODE_RECOVERY_WIZARD = 4, WCF_DIR = '.';
$mode = RECOVERY_MODE_RECOVERY_WIZARD;
$native = %s;
$_GET['wizard_phase'] = 'plan';
function recoveryHomeUrl($auth) { return '/'; }
function recoverySessionGetEmergencyFixed($auth) { return null; }
function recoveryWizardLoadState($auth) { return ['packageLabel'=>'com.example.demo']; }
function recoveryBuildSystemDiagnosis(...$args) {
    return ['missingBootstrapClasses'=>[], 'bootstrapNeutralizeCandidates'=>0, 'orphanedDbEventListeners'=>[]];
}
function recoveryWizardSaveState(...$args) {}
function recoveryResolveWizardExtractDir($auth) { return %s; }
function recoveryBuildWizardRecommendations(...$args) { return ['steps'=>[]]; }
function recoveryRenderPanelStart(...$args) {}
function recoveryRenderPanelEnd() {}
function recoveryRenderWizardRecommendationsPanel(...$args) {}
function recoveryRenderAlert(...$args) {}
require 'lib/Recovery/Modes/recovery_wizard.php';
""" % (native, archive))
                    form = re.search(r'<form id="recoveryPlanForm".*?</form>', html, re.S).group()
                    self.assertEqual(html.count('id="wizard_package_file_plan"'), 1)
                    self.assertIn('name="package_file"', form)

    def test_explicit_input_and_followup_steps_continue(self):
        for data in ("$_GET['package_identifier']='com.example.one';",
                     "$_SERVER['REQUEST_METHOD']='POST'; $_POST['package_identifier']='org.example.two';",
                     "$_SERVER['REQUEST_METHOD']='POST'; $_FILES['package_file']=['error'=>UPLOAD_ERR_OK];",
                     "$_POST['uninstall_step']='backup';"):
            with self.subTest(data=data):
                self.assertEqual('continue', self.render(data + "echo recoveryUninstallShouldShowInputForm() ? 'form' : 'continue';"))
