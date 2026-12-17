<?php

declare(strict_types=1);

// Local maintenance only. Never accept inventories, paths or confirmations via HTTP.
if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

ini_set('display_errors', '0');
require __DIR__ . '/paths.php';
require __DIR__ . '/lib/Recovery/Bootstrap/Database.php';
require __DIR__ . '/lib/Recovery/FileLog.php';

$action = $argv[1] ?? '';
$expected = ['capture' => 3, 'preview' => 5, 'restore' => 6];
if ($argc !== ($expected[$action] ?? null)) {
    fwrite(STDERR, "file-log.php capture PACKAGE | preview BEFORE FAILED PRIVATE_DIR | restore BEFORE FAILED PRIVATE_DIR CONFIRMATION\n");
    exit(2);
}

function readFileLogSnapshot(string $path): array
{
    if (!is_file($path) || is_link($path) || filesize($path) > 16777216) {
        throw new RuntimeException('Invalid inventory file');
    }

    return json_decode(file_get_contents($path), true, 8, JSON_THROW_ON_ERROR);
}

try {
    define('RECOVERY_PACKAGE_DIR', __DIR__);
    $db = recoveryBootstrapDatabase();
    $log = new \Recovery\FileLog($db, WCF_N, realpath(WCF_DIR));
    if ($action === 'capture') {
        $result = $log->capture($argv[2]);
    } else {
        $before = readFileLogSnapshot($argv[2]);
        $failed = readFileLogSnapshot($argv[3]);
        $result = $action === 'preview'
            ? $log->preview($before, $failed, $argv[4])
            : $log->restore($before, $failed, $argv[4], $argv[5]);
    }
    echo json_encode($result, JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES), "\n";
} catch (\Recovery\FileLogException $e) {
    fwrite(STDERR, $e->getMessage() . ". Review the file log and quarantine before retrying.\n");
    exit(1);
} catch (Throwable $e) {
    // The database driver can include connection details in exceptions.
    fwrite(STDERR, "File log operation failed. Check the inventories, installation, queue and quarantine before retrying.\n");
    exit(1);
}
