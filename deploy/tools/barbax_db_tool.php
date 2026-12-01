<?php
/**
 * Barbax SEO deploy helper (issue #3). Temporary: deploy/deploy.py uploads it to the site root under a random
 * name, uses it and deletes it at the end. It reads the database credentials from the shop's own config.php, so
 * no password is ever sent over the network or written to logs.
 *
 * Every request needs the header "X-Barbax-Token: <token>"; only the SHA-256 of the token is stored in this file
 * (deploy.py substitutes it at upload time). A copy with the placeholder left in place refuses every request.
 *
 * Actions (POST; "action" and the other parameters in the query string, SQL/HTML as the raw body):
 *   info    — PHP/MySQL versions, DB_PREFIX, table count, max_allowed_packet (no secrets)
 *   dump    — streams an SQL dump of every table of the shop database (DROP/CREATE/INSERT)
 *   sql     — executes the SQL in the request body (oc_ is replaced with DB_PREFIX for the shop tables);
 *             stops at the first error, returns JSON {ok, statements, affected, error}
 *   select  — runs one read-only SELECT/SHOW query and returns the rows as JSON (used by the verification step)
 *   home    — replaces the home page HTML module that contains the text "marker" with the HTML in the body;
 *             with dry=1 only reports what would change
 *   cache   — deletes the ocStore cache files (system/storage/cache/cache.*) so new SEO URLs/meta show at once
 */
error_reporting(0);
ini_set('display_errors', '0');
@set_time_limit(600);

const TOKEN_SHA256 = '__TOKEN_SHA256__';

function out_json($data, $code = 200) {
	http_response_code($code);
	header('Content-Type: application/json; charset=utf-8');
	echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
	exit;
}

$token = isset($_SERVER['HTTP_X_BARBAX_TOKEN']) ? $_SERVER['HTTP_X_BARBAX_TOKEN'] : '';
if (strlen(TOKEN_SHA256) !== 64 || $token === '' || !hash_equals(TOKEN_SHA256, hash('sha256', $token))) {
	out_json(array('ok' => false, 'error' => 'forbidden'), 403);
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
	out_json(array('ok' => false, 'error' => 'POST only'), 405);
}

require __DIR__ . '/config.php';
mysqli_report(MYSQLI_REPORT_OFF); // PHP 8.1+ throws by default; errors are reported as JSON instead
$db = mysqli_init();
if (!@$db->real_connect(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, defined('DB_PORT') ? (int)DB_PORT : 3306)) {
	out_json(array('ok' => false, 'error' => 'database connection failed'), 500);
}
$db->set_charset('utf8');
$db->query("SET SESSION sql_mode = 'NO_ENGINE_SUBSTITUTION'");

// parameters in the query string, the SQL/HTML as the raw request body (Content-Type: application/octet-stream)
$action = isset($_GET['action']) ? $_GET['action'] : '';
$body = (string)file_get_contents('php://input');

/** oc_<table> -> DB_PREFIX<table> for the tables the SEO SQL touches (never touches text inside values). */
function with_prefix($sql) {
	if (DB_PREFIX === 'oc_') {
		return $sql;
	}
	$tables = 'event|setting|seo_url|language|module|category_description|product_description|information|information_description|information_to_store|information_to_layout';
	return preg_replace('/(?<![A-Za-z0-9_])oc_(?=(' . $tables . ')(?![A-Za-z0-9_]))/', DB_PREFIX, $sql);
}

/** Splits SQL into statements; understands quotes, backslash escapes and -- / # / C-style comments. */
function split_sql($sql) {
	$out = array();
	$cur = '';
	$len = strlen($sql);
	$q = '';
	for ($i = 0; $i < $len; $i++) {
		$c = $sql[$i];
		if ($q !== '') {
			$cur .= $c;
			if ($c === '\\' && $q !== '`' && $i + 1 < $len) {
				$cur .= $sql[++$i];
			} elseif ($c === $q) {
				$q = '';
			}
			continue;
		}
		if ($c === "'" || $c === '"' || $c === '`') {
			$q = $c;
			$cur .= $c;
		} elseif (($c === '-' && substr($sql, $i, 3) === '-- ') || $c === '#') {
			$j = strpos($sql, "\n", $i);
			$i = $j === false ? $len : $j;
			$cur .= "\n";
		} elseif ($c === '/' && substr($sql, $i, 2) === '/*') {
			$j = strpos($sql, '*/', $i + 2);
			$i = $j === false ? $len : $j + 1;
		} elseif ($c === ';') {
			if (trim($cur) !== '') {
				$out[] = trim($cur);
			}
			$cur = '';
		} else {
			$cur .= $c;
		}
	}
	if (trim($cur) !== '') {
		$out[] = trim($cur);
	}
	return $out;
}

function sql_value($db, $v) {
	return $v === null ? 'NULL' : "'" . $db->real_escape_string($v) . "'";
}

switch ($action) {
	case 'info':
		$tables = 0;
		$res = $db->query('SHOW TABLES');
		while ($res && $res->fetch_row()) {
			$tables++;
		}
		$packet = $db->query("SHOW VARIABLES LIKE 'max_allowed_packet'")->fetch_row();
		out_json(array('ok' => true, 'php' => PHP_VERSION, 'mysql' => $db->server_info, 'prefix' => DB_PREFIX,
		               'tables' => $tables, 'max_allowed_packet' => (int)$packet[1],
		               'cache_dir_writable' => defined('DIR_CACHE') && is_writable(DIR_CACHE)));

	case 'dump':
		header('Content-Type: application/sql; charset=utf-8');
		echo "-- barbax_db_tool dump " . gmdate('Y-m-d H:i:s') . " UTC, MySQL " . $db->server_info . "\n";
		echo "SET NAMES utf8;\nSET FOREIGN_KEY_CHECKS = 0;\nSET SESSION sql_mode = 'NO_ENGINE_SUBSTITUTION';\n";
		$names = array();
		$res = $db->query('SHOW FULL TABLES');
		while ($row = $res->fetch_row()) {
			if ($row[1] === 'BASE TABLE') {
				$names[] = $row[0];
			}
		}
		foreach ($names as $t) {
			$create = $db->query('SHOW CREATE TABLE `' . $t . '`')->fetch_row();
			echo "\nDROP TABLE IF EXISTS `$t`;\n" . $create[1] . ";\n";
			$rows = $db->query('SELECT * FROM `' . $t . '`', MYSQLI_USE_RESULT);
			$batch = array();
			$size = 0;
			while ($r = $rows->fetch_row()) {
				$v = '(' . implode(',', array_map(function ($x) use ($db) { return sql_value($db, $x); }, $r)) . ')';
				$batch[] = $v;
				$size += strlen($v);
				if ($size > 200000) {
					echo "INSERT INTO `$t` VALUES\n" . implode(",\n", $batch) . ";\n";
					$batch = array();
					$size = 0;
				}
			}
			$rows->free();
			if ($batch) {
				echo "INSERT INTO `$t` VALUES\n" . implode(",\n", $batch) . ";\n";
			}
		}
		echo "\nSET FOREIGN_KEY_CHECKS = 1;\n-- end of dump (" . count($names) . " tables)\n";
		exit;

	case 'sql':
		$statements = split_sql(with_prefix($body));
		$done = 0;
		$affected = 0;
		foreach ($statements as $s) {
			if (!$db->query($s)) {
				out_json(array('ok' => false, 'statements' => $done, 'affected' => $affected,
				               'error' => $db->error, 'statement' => mb_substr($s, 0, 300, 'UTF-8')));
			}
			$done++;
			$affected += max(0, $db->affected_rows);
		}
		out_json(array('ok' => true, 'statements' => $done, 'affected' => $affected));

	case 'select':
		$q = trim(with_prefix($body));
		if (!preg_match('/^(SELECT|SHOW)\s/i', $q) || count(split_sql($q)) !== 1) {
			out_json(array('ok' => false, 'error' => 'only one SELECT/SHOW query is allowed'), 400);
		}
		$res = $db->query($q);
		if (!$res) {
			out_json(array('ok' => false, 'error' => $db->error));
		}
		out_json(array('ok' => true, 'rows' => $res->fetch_all(MYSQLI_ASSOC)));

	case 'home':
		$marker = isset($_GET['marker']) ? $_GET['marker'] : '';
		$dry = !empty($_GET['dry']);
		if ($marker === '' || trim($body) === '') {
			out_json(array('ok' => false, 'error' => 'marker and body are required'), 400);
		}
		// ocStore keeps the module form through htmlspecialchars(ENT_COMPAT); the html module decodes it on output.
		$h1 = preg_match('#^\s*<h1[^>]*>(.*?)</h1>\s*#su', $body, $m) ? html_entity_decode($m[1], ENT_QUOTES, 'UTF-8') : '';
		$rest = $h1 !== '' ? substr($body, strlen($m[0])) : $body;
		$found = array();
		$res = $db->query('SELECT module_id, name, code, setting FROM `' . DB_PREFIX . 'module`');
		while ($row = $res->fetch_assoc()) {
			$setting = json_decode($row['setting'], true);
			if (!is_array($setting) || empty($setting['module_description']) || !is_array($setting['module_description'])) {
				continue;
			}
			foreach ($setting['module_description'] as $lang => $d) {
				$title = isset($d['title']) ? html_entity_decode($d['title'], ENT_QUOTES, 'UTF-8') : '';
				$text = isset($d['description']) ? html_entity_decode($d['description'], ENT_QUOTES, 'UTF-8') : '';
				if (mb_stripos($title, $marker) === false && mb_stripos($text, $marker) === false) {
					continue;
				}
				$in_title = mb_stripos($title, $marker) !== false;
				// a template that prints the title as <h1> keeps doing so: the H1 goes to the title, the rest to the text
				if ($in_title && $h1 !== '') {
					$setting['module_description'][$lang]['title'] = htmlspecialchars($h1, ENT_COMPAT, 'UTF-8');
					$setting['module_description'][$lang]['description'] = htmlspecialchars($rest, ENT_COMPAT, 'UTF-8');
				} else {
					$setting['module_description'][$lang]['description'] = htmlspecialchars($body, ENT_COMPAT, 'UTF-8');
				}
				$found[] = array('module_id' => (int)$row['module_id'], 'name' => $row['name'], 'code' => $row['code'],
				                 'language' => $lang, 'marker_in' => $in_title ? 'title' : 'description',
				                 'old_length' => mb_strlen($text, 'UTF-8'));
				if (!$dry) {
					$json = json_encode($setting, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
					$db->query('UPDATE `' . DB_PREFIX . 'module` SET setting = ' . sql_value($db, $json) . ' WHERE module_id = ' . (int)$row['module_id']);
				}
			}
		}
		out_json(array('ok' => count($found) > 0, 'dry' => $dry, 'modules' => $found,
		               'error' => $found ? null : 'no module contains the marker'));

	case 'cache':
		$n = 0;
		if (defined('DIR_CACHE')) {
			foreach (glob(rtrim(DIR_CACHE, '/') . '/cache.*') ?: array() as $f) {
				if (is_file($f) && @unlink($f)) {
					$n++;
				}
			}
		}
		out_json(array('ok' => true, 'deleted' => $n));
}
out_json(array('ok' => false, 'error' => 'unknown action'), 400);
