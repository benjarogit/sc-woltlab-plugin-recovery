<?php

declare(strict_types=1);

namespace Recovery;

final class FileLogException extends \RuntimeException
{
}

/**
 * Reconcile a single package after its original files have been restored.
 * The two trusted inventories are captured separately, before any file repair.
 */
final class FileLog
{
    private string $prefix;

    public function __construct(private object $db, int $number, private string $site)
    {
        if ($number < 1 || realpath($site) !== $site || $site === '/') {
            throw new \InvalidArgumentException('Invalid installation');
        }
        $this->prefix = "wcf{$number}_";
    }

    private function query(string $sql, array $parameters = []): object
    {
        $statement = $this->db->prepareStatement($sql);
        $statement->execute($parameters);

        return $statement;
    }

    private function inventory(string $package, bool $lock): array
    {
        if (!preg_match('/^[a-z0-9_-]+(?:\.[a-z0-9_-]+)+$/D', $package) || $package === 'com.woltlab.wcf') {
            throw new \InvalidArgumentException('Expected an extension package');
        }
        $suffix = $lock ? ' FOR UPDATE' : '';
        $owner = $this->query(
            "SELECT packageID, package, packageVersion FROM {$this->prefix}package WHERE package = ?" . $suffix,
            [$package]
        );
        $row = $owner->fetchArray();
        if (!$row || $row['package'] !== $package || (int) $row['packageID'] < 2 || !$row['packageVersion'] || $owner->fetchArray()) {
            throw new FileLogException('Package identity is ambiguous');
        }
        $id = (int) $row['packageID'];
        $files = [];
        $applications = [];
        $entries = $this->query(
            "SELECT application, filename, sha256, lastUpdated FROM {$this->prefix}package_installation_file_log WHERE packageID = ?" . $suffix,
            [$id]
        );
        while ($entry = $entries->fetchArray()) {
            $applications[$entry['application']] = true;
            $key = $entry['application'] . '/' . $entry['filename'];
            if (isset($files[$key]) || !is_string($entry['sha256']) || strlen($entry['sha256']) !== 32
                || !is_numeric($entry['lastUpdated']) || (int) $entry['lastUpdated'] < 1) {
                throw new FileLogException('Incomplete file registration');
            }
            $files[$key] = [bin2hex($entry['sha256']), (int) $entry['lastUpdated']];
        }
        if (!$files) {
            throw new FileLogException('Empty file log');
        }
        ksort($files, SORT_STRING);

        // Registration alone cannot prove that a new script did not exist before the update.
        $unregistered = [];
        ksort($applications, SORT_STRING);
        foreach ($applications as $app => $_) {
            if (!preg_match('/^[a-z][a-z0-9_]*$/D', $app)) {
                throw new FileLogException('Invalid application directory');
            }
            if ($app === 'wcf') {
                continue;
            }
            $dir = $this->site . '/' . $app . '/acp';
            if (!file_exists($dir) && !is_link($dir)) {
                continue;
            }
            if (realpath($dir) !== $dir || !is_dir($dir) || ($names = scandir($dir)) === false) {
                throw new FileLogException('Cannot verify the ACP directory');
            }
            foreach ($names as $name) {
                $key = $app . '/acp/' . $name;
                if (str_ends_with(strtolower($name), '.php') && !isset($files[$key])) {
                    $unregistered[] = $key;
                }
            }
        }

        return ['package' => $package, 'id' => $id, 'version' => $row['packageVersion'],
            'unregistered' => $unregistered, 'files' => $files];
    }

    private function verifyFiles(array $files): void
    {
        $seen = [];
        foreach ($files as $key => [$digest]) {
            if (!preg_match('~^([a-z][a-z0-9_]*)/([^\\\\\x00-\x1f]+)$~D', $key, $parts)
                || array_intersect(explode('/', $parts[2]), ['', '.', '..'])) {
                throw new FileLogException('Invalid registered path');
            }
            $path = $this->site . '/' . ($parts[1] === 'wcf' ? $parts[2] : $key);
            clearstatcache(true, $path);
            if (isset($seen[$path]) || realpath($path) !== $path || !is_file($path)
                || !hash_equals($digest, hash_file('sha256', $path))) {
                throw new FileLogException('Registered files differ from the expected snapshot');
            }
            $seen[$path] = true;
        }
    }

    public function capture(string $package): array
    {
        $snapshot = $this->inventory($package, false);
        $this->verifyFiles($snapshot['files']);

        return $snapshot;
    }

    private function plan(array $before, array $failed, bool $lock): array
    {
        $current = $this->inventory($failed['package'], $lock);
        if ($failed !== $current || !is_array($before['files'] ?? null)
            || array_replace($before, ['files' => $current['files']]) !== $current
            || !$before['files'] || array_diff_key($before['files'], $current['files'])) {
            throw new FileLogException('Stale or incompatible inventories');
        }
        $engine = $this->query(
            'SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = ?',
            [$this->prefix . 'package_installation_file_log']
        )->fetchArray();
        if (($engine['ENGINE'] ?? '') !== 'InnoDB'
            || $this->query("SELECT queueID FROM {$this->prefix}package_installation_queue LIMIT 1" . ($lock ? ' FOR UPDATE' : ''))->fetchArray()) {
            throw new FileLogException('Requires InnoDB and an empty installation queue');
        }

        $expected = $before['files'];
        $updates = [];
        $script = null;
        foreach ($current['files'] as $key => $entry) {
            if (!array_key_exists($key, $before['files'])) {
                if ($script !== null || !preg_match('~^(?!wcf/)[a-z][a-z0-9_]*/acp/[a-zA-Z0-9_-]+\.php$~D', $key)) {
                    throw new FileLogException('Unrecognized added file');
                }
                $script = $key;
                $expected[$key] = $entry;
                continue;
            }
            $prior = $before['files'][$key];
            if (!is_array($prior) || array_keys($prior) !== [0, 1] || !is_string($prior[0])
                || !preg_match('/^[0-9a-f]{64}$/D', $prior[0]) || !is_int($prior[1])
                || $prior[1] <= 0 || $prior[1] > $entry[1]) {
                throw new FileLogException('Invalid baseline');
            }
            if ($prior !== $entry) {
                $updates[$key] = $prior;
            }
        }
        $this->verifyFiles($expected);
        // A WCF-relative name can alias a file registered under an application.
        $owned = [];
        foreach ($expected as $key => $_) {
            $owned[str_starts_with($key, 'wcf/') ? substr($key, 4) : $key] = true;
        }
        $foreign = $this->query(
            "SELECT application, filename FROM {$this->prefix}package_installation_file_log WHERE packageID <> ?"
            . ($lock ? ' FOR UPDATE' : ''),
            [$current['id']]
        );
        while ($row = $foreign->fetchArray()) {
            $name = ($row['application'] === 'wcf' ? '' : $row['application'] . '/') . $row['filename'];
            if (isset($owned[$name])) {
                throw new FileLogException('Conflicting file registration');
            }
        }
        if ($script !== null) {
            $path = $this->site . '/' . $script;
            $application = explode('/', $script, 2)[0] . '/';
            $known = array_filter(array_keys($before['files']), static fn($key) => str_starts_with($key, $application));
            if (!$known || in_array(strtolower(basename($path)), ['index.php', 'global.php'], true) || stat($path)['nlink'] !== 1) {
                throw new FileLogException('Protected or linked script');
            }
        }
        if (!$updates && $script === null) {
            throw new FileLogException('No changes to reconcile');
        }

        return [$updates, $script];
    }

    public function preview(array $before, array $failed, string $storage): array
    {
        [$updates, $script] = $this->plan($before, $failed, false);
        $summary = ['package' => $before['package'], 'version' => $before['version'],
            'restore' => array_keys($updates), 'quarantine' => $script];
        $summary['confirmation'] = $this->confirmation($before, $failed, $storage);

        return $summary;
    }

    private function confirmation(array $before, array $failed, string $storage): string
    {
        if ($storage === '/' || realpath($storage) !== $storage || !is_dir($storage) || (fileperms($storage) & 0777) !== 0700
            || str_starts_with($storage . '/', $this->site . '/') || !is_writable($storage)) {
            throw new FileLogException('Use a private directory outside the installation');
        }

        return hash('sha256', json_encode([$this->site, $this->prefix, $storage, $before, $failed], JSON_THROW_ON_ERROR));
    }

    public function restore(array $before, array $failed, string $storage, string $confirmation): array
    {
        if (!hash_equals($this->confirmation($before, $failed, $storage), $confirmation)
            || $this->db->isInsideTransaction() || !$this->db->beginTransaction()) {
            throw new FileLogException('Missing confirmation or transaction');
        }
        $moved = false;
        $destination = $storage . '/' . $confirmation . '.quarantine';
        try {
            [$updates, $script] = $this->plan($before, $failed, true);
            $table = $this->prefix . 'package_installation_file_log';
            $where = ' WHERE packageID = ? AND application = ? AND filename = ? AND sha256 = UNHEX(?) AND lastUpdated = ?';
            foreach ($updates + ($script === null ? [] : [$script => null]) as $key => $prior) {
                [$app, $name] = explode('/', $key, 2);
                $params = [$before['id'], $app, $name, ...$failed['files'][$key]];
                $statement = $prior === null
                    ? $this->query("DELETE FROM {$table}" . $where, $params)
                    : $this->query("UPDATE {$table} SET sha256 = UNHEX(?), lastUpdated = ?" . $where, [...$prior, ...$params]);
                if ($statement->getAffectedRows() !== 1) {
                    throw new FileLogException('Unexpected file log change');
                }
            }
            if ($script !== null) {
                $source = $this->site . '/' . $script;
                clearstatcache(true);
                if (realpath($source) !== $source || stat($source)['nlink'] !== 1
                    || stat($source)['dev'] !== stat($storage)['dev']
                    || file_exists($destination) || is_link($destination)
                    || hash_file('sha256', $source) !== $failed['files'][$script][0]
                    || !rename($source, $destination)) {
                    throw new FileLogException('Cannot safely quarantine the script');
                }
                $moved = true;
                if (hash_file('sha256', $destination) !== $failed['files'][$script][0]) {
                    throw new FileLogException('Script changed during quarantine');
                }
            }
            if ($this->capture($before['package']) !== $before
                || ($moved && (file_exists($source) || is_link($source)))
                || !$this->db->commitTransaction()) {
                throw new FileLogException('File log verification failed');
            }

            return ['restored' => count($updates), 'quarantined' => $moved ? basename($destination) : null];
        } catch (\Throwable $error) {
            if ($this->db->isInsideTransaction()) {
                if (!$this->db->rollBackTransaction()) {
                    throw new FileLogException('Review transaction and quarantine manually', 0, $error);
                }
                if ($moved && (file_exists($source) || is_link($source) || !rename($destination, $source))) {
                    throw new FileLogException('Rollback requires manual quarantine review', 0, $error);
                }
            }
            throw $error;
        }
    }
}
