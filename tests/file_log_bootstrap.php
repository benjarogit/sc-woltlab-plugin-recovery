<?php

declare(strict_types=1);

// The CLI test copies this adapter into a temporary installation.
require __DIR__ . '/file_log_database.php';

function recoveryBootstrapDatabase(): FixtureDatabase
{
    define('WCF_N', 1);
    define('WCF_DIR', recoveryWcfRoot());
    $path = dirname(WCF_DIR) . '/records.json';
    $db = new FixtureDatabase();
    $db->records = json_decode(file_get_contents($path), true, 8, JSON_THROW_ON_ERROR);
    register_shutdown_function(static function () use ($db, $path): void {
        check(!$db->isInsideTransaction());
        file_put_contents($path, json_encode($db->records, JSON_THROW_ON_ERROR));
    });

    return $db;
}
