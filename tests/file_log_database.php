<?php

declare(strict_types=1);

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
