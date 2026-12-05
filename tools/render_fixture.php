<?php
// Reference renderer: php tools/render_fixture.php <fixture.json> <kind> [tab]
// kind = match | player | search | home. Mirrors index.php without page caches.
$fixture = json_decode(file_get_contents($argv[1]), true);
$kind = $argv[2]; $tab = $argv[3] ?? 'overview';
$_SERVER['REQUEST_METHOD'] = 'GET';
if ($kind === 'match') { $_SERVER['REQUEST_URI'] = "/matches/{$fixture['match_id']}/{$tab}"; }
elseif ($kind === 'player') { $_SERVER['REQUEST_URI'] = "/players/{$fixture['account_id']}"; }
elseif ($kind === 'search') { $_SERVER['REQUEST_URI'] = '/search?q=' . rawurlencode($fixture['query']); $_GET['q'] = $fixture['query']; }
else { $_SERVER['REQUEST_URI'] = '/'; }
require __DIR__ . '/../src/core.php';
$route = resolve_route($config);
if ($kind === 'match') {
    $current_tab = $tab;
    $page = $fixture; extract($page, EXTR_SKIP);
    require __DIR__ . '/../src/header.php';
    if (($parse_status ?? 'parsed') === 'metadata') { require __DIR__ . '/../src/views/match_unparsed.php'; }
    elseif ($current_tab === 'vision') { require __DIR__ . '/../src/views/vision.php'; }
    elseif ($current_tab === 'overview') { require __DIR__ . '/../src/views/overview.php'; }
    elseif ($current_tab === 'laning') { require __DIR__ . '/../src/views/laning.php'; }
    elseif (in_array($current_tab, match_tab_keys(), true)) { require __DIR__ . '/../src/views/' . $current_tab . '.php'; }
    else { render_error_box('Раздел не найден', 'Такой вкладки матча нет.', ['Матч доступен: ' . match_url((string) $match_id, 'overview'), 'Вижен доступен: ' . match_url((string) $match_id, 'vision'), 'Лейнинг доступен: ' . match_url((string) $match_id, 'laning')]); }
    require __DIR__ . '/../src/footer.php';
} elseif ($kind === 'player') {
    $page_title = 'Профиль игрока';
    $page = $fixture; extract($page, EXTR_SKIP);
    require __DIR__ . '/../src/header.php';
    render_player_profile($player_profile, $player_matches, $heroes, $player_stats ?? []);
    require __DIR__ . '/../src/footer.php';
} elseif ($kind === 'search') {
    $page_title = 'Поиск'; $search_query = (string) $fixture['query'];
    $page = $fixture; extract($page, EXTR_SKIP);
    require __DIR__ . '/../src/header.php';
    render_search_page($query, $search_players, $search_match);
    require __DIR__ . '/../src/footer.php';
} else {
    $page_title = 'OpenDoter';
    require __DIR__ . '/../src/header.php';
    render_home_page(null, null);
    require __DIR__ . '/../src/footer.php';
}
