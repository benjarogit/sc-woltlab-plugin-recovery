<?php

declare(strict_types=1);

require 'recovery-src/lib/Recovery/FileLog.php';
require __DIR__ . '/file_log_database.php';

$site = $argv[1] . '/site';
$storage = $argv[1] . '/private';
mkdir($storage, 0700);
mkdir($site . '/demo/acp', 0700, true);
$db = new FixtureDatabase();
$log = new \Recovery\FileLog($db, 1, $site);
$write = static function ($name, $bytes, $stamp) use ($site, $db) {
    file_put_contents($site . '/demo/' . $name, $bytes);
    $db->records[$name] = [hash('sha256', $bytes), $stamp];
};
$write('Item.class.php', 'old', 1);
$write('same.txt', 'same', 1);
$before = $log->capture('com.example.demo');
file_put_contents($site . '/demo/acp/update.php', 'existing');
$existing = $log->capture('com.example.demo');
$write('Item.class.php', 'new', 2);
$write('same.txt', 'same', 2);
$write('acp/update.php', 'extra', 2);
$failed = $log->capture('com.example.demo');
$script = $site . '/demo/acp/update.php';
$class = $site . '/demo/Item.class.php';
file_put_contents($class, 'old');
try {
    $log->preview($existing, $failed, $storage);
    throw new RuntimeException('Proposed moving an existing unregistered file');
} catch (\Recovery\FileLogException $e) {
    check(is_file($script));
}
$plan = $log->preview($before, $failed, $storage);
check($plan['restore'] === ['demo/Item.class.php', 'demo/same.txt'] && $plan['quarantine'] === 'demo/acp/update.php');
$token = $plan['confirmation'];
$reject = static function ($confirmation) use ($db, $log, $before, $failed, $storage, $script) {
    $rows = $db->records;
    $bytes = file_get_contents($script);
    try {
        $log->restore($before, $failed, $storage, $confirmation);
    } catch (\Recovery\FileLogException $e) {
        check(!$db->isInsideTransaction() && $db->records === $rows);
        check(file_get_contents($script) === $bytes && count(scandir($storage)) === 2);
        return;
    }
    throw new RuntimeException('Accepted a divergent state');
};
$reject('unconfirmed');
foreach (['busy', 'failWrite', 'failCheck'] as $fault) {
    $db->$fault = true;
    $reject($token);
    $db->$fault = false;
}
$db->foreign = [['application' => 'wcf', 'filename' => 'demo/acp/update.php']];
$reject($token);
$db->foreign = [];
$db->records['same.txt'][1]++;
$reject($token);
$db->records['same.txt'][1]--;
file_put_contents($script, 'local');
$reject($token);
file_put_contents($script, 'extra');
file_put_contents($class, 'local');
$reject($token);
file_put_contents($class, 'old');
$result = $log->restore($before, $failed, $storage, $token);
check($result['restored'] === 2 && $log->capture('com.example.demo') === $before);
check(!file_exists($script) && file_get_contents($storage . '/' . $result['quarantined']) === 'extra');
echo "verified\n";
