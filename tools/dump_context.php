<?php
// Usage: php tools/dump_context.php match <id> | player <account_id> | search <query>
$_SERVER['REQUEST_URI'] = '/';
require __DIR__ . '/../src/core.php';
$kind = $argv[1]; $arg = $argv[2];
if ($kind === 'match') { $ctx = load_match_context($config, $arg, true); }
elseif ($kind === 'player') { $ctx = load_player_context($config, $arg, 1, true); }
else { $ctx = load_search_context($config, $arg); }
echo json_encode($ctx, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_PRESERVE_ZERO_FRACTION);
