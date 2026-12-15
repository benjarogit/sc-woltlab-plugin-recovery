<?php

declare(strict_types=1);

require 'recovery-src/lib/Recovery/FileLog.php';

function check(bool $ok): void
{
    if (!$ok) {
        throw new RuntimeException('Unexpected result');
    }
}

final class FixtureDatabase
{
    public array $records = [];
    public array $foreign = [];
    public bool $busy = false;
    public bool $failCheck = false;
    public bool $failWrite = false;
    private ?array $original = null;

    public function isInsideTransaction(): bool
    {
        return $this->original !== null;
    }

    public function beginTransaction(): bool
    {
        $this->original = $this->records;
        return true;
    }

    public function commitTransaction(): bool
    {
        $this->original = null;
        return true;
    }

    public function rollBackTransaction(): bool
    {
        $this->records = $this->original;
        $this->original = null;
        return true;
    }

    public function prepareStatement(string $sql): object
    {
        return new class($this, $sql) {
            private array $rows = [];
            private int $affected = 0;

            public function __construct(private FixtureDatabase $db, private string $sql) {}

            public function fetchArray(): array|false
            {
                return array_shift($this->rows) ?? false;
            }

            public function getAffectedRows(): int
            {
                return $this->affected;
            }

            public function execute(array $params): void
            {
                $db = $this->db;
                $sql = $this->sql;
                if (str_starts_with($sql, 'SELECT packageID,')) {
                    $this->rows[] = ['packageID' => 2, 'package' => 'com.example.demo', 'packageVersion' => '1.0.0'];
                } elseif (str_starts_with($sql, 'SELECT ENGINE')) {
                    $this->rows[] = ['ENGINE' => 'InnoDB'];
                } elseif (str_starts_with($sql, 'SELECT queueID')) {
                    $this->rows = $db->busy ? [['queueID' => 3]] : [];
                } elseif (str_contains($sql, 'packageID <>')) {
                    $this->rows = $db->foreign;
                } elseif (str_starts_with($sql, 'SELECT application')) {
                    check($params === [2]);
                    foreach ($db->records as $name => [$bytes, $time]) {
                        $this->rows[] = ['application' => 'demo', 'filename' => $name,
                            'sha256' => hex2bin($bytes), 'lastUpdated' => $time];
                    }
                    if ($db->failCheck && !isset($db->records['acp/update.php'])) {
                        $this->rows = [];
                    }
                } else {
                    check($db->isInsideTransaction());
                    $deleting = str_starts_with($sql, 'DELETE');
                    if (!$deleting) {
                        check(str_starts_with($sql, 'UPDATE'));
                        $old = array_splice($params, 0, 2);
                    }
                    [$id, $app, $name, $digest, $time] = $params;
                    check($id === 2 && $app === 'demo' && $db->records[$name] === [$digest, $time]);
                    if ($deleting) {
                        if ($db->failWrite) {
                            return;
                        }
                        unset($db->records[$name]);
                    } else {
                        $db->records[$name] = $old;
                    }
                    $this->affected = 1;
                }
            }
        };
    }
}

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
