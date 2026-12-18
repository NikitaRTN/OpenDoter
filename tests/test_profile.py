"""Port of tests/test_profile.php (profile workspace regressions)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.core import Request, with_request  # noqa: E402


def capture(render_callable):
    request = Request("GET", "/players/123", "", {}, {}, b"", [])
    with_request(request, render_callable)
    return request.body()


class ProfileTests(unittest.TestCase):
    def test_lifetime_hero_list_not_truncated(self):
        from src.player_data import compute_player_stats

        raw = [{"hero_id": i, "games": 21 - i, "win": 1} for i in range(1, 21)]
        stats = compute_player_stats([], [], [], raw)
        self.assertEqual(len(stats["top_heroes"]), 20, "Lifetime hero list truncated")

        rows = [{"hero_id": i, "player_slot": 0, "radiant_win": True, "kills": 1,
                 "deaths": 1, "assists": 1, "duration": 1200} for i in range(1, 16)]
        stats = compute_player_stats(rows, {}, [], [])
        self.assertEqual(len(stats["top_heroes"]), 15, "Fallback hero list truncated")

    def test_profile_workspace_markup(self):
        from src.components.player import render_player_profile
        from src.player_data import compute_player_stats

        rows = [{"hero_id": i, "player_slot": 0, "radiant_win": True, "kills": 1,
                 "deaths": 1, "assists": 1, "duration": 1200} for i in range(1, 16)]
        stats = compute_player_stats(rows, {}, [], [])
        html = capture(lambda: render_player_profile(
            {"profile": {"account_id": 123, "personaname": "Fixture"}}, [], {},
            {"top_heroes": stats["top_heroes"], "include_turbo": True}))
        self.assertIn("data-profile-workspace", html)
        self.assertIn("data-profile-filters", html)
        self.assertEqual(html.count("data-hero-name="), 15, "Not all heroes rendered")
        self.assertLess(
            html.find("data-match-breakdown"), html.find('id="profile-heroes"'),
            "Score details must stay by match history")
        self.assertIn("data-profile-skill", html, "Header site rating missing")
        self.assertNotIn("mmr-estimate", html, "Legacy OpenDota MMR estimate visible")
        self.assertNotIn("Все + Turbo", html, "Redundant all-mode badges")
        self.assertNotIn("turbo-toggle", html, "Redundant all-mode badges")
        self.assertIn("profile-rating-rank", html, "Paired rating cards missing")
        self.assertIn('href="#impact-method" data-profile-skill', html, "Paired rating cards missing")

    def test_rank_tier_estimates(self):
        from src.components.player import render_player_profile

        rank_html = capture(lambda: render_player_profile(
            {"profile": {"account_id": 123}, "rank_tier": 44, "computed_mmr": 3982}, [], {}, {}))
        self.assertNotIn("3982", rank_html, "Estimated medal MMR must be explicit")
        self.assertIn("≈ ", rank_html, "Estimated medal MMR must be explicit")

        mmr_html = capture(lambda: render_player_profile(
            {"profile": {"account_id": 123}, "competitive_rank": 2345}, [], {}, {}))
        self.assertIn("2345", mmr_html, "Published MMR missing")

    def test_workspace_js_without_coverage_noise(self):
        js = (Path(__file__).resolve().parents[1] / "src" / "assets" / "profile-workspace.js").read_text(encoding="utf-8")
        self.assertNotIn("<small>${m.impact.coverage}%", js, "Coverage noise returned")
        self.assertNotIn("покрытие метрик ${s.coverage}", js, "Coverage noise returned")

    def test_unavailable_profile_data_not_zero(self):
        from src.components.player import render_player_profile
        from src.player_data import compute_player_stats

        empty = compute_player_stats([], {}, {"win": 0, "lose": 0}, [])
        empty_html = capture(lambda: render_player_profile(
            {"profile": {"account_id": 328373950, "personaname": "Fixture"}}, [], {}, empty))
        self.assertGreaterEqual(empty_html.count("Нет данных от OpenDota"), 3)
        self.assertIn("Матчи недоступны", empty_html,
                      "Unavailable profile data displayed as real zeros")

        played = compute_player_stats(
            [{"hero_id": 1, "player_slot": 0, "radiant_win": False, "kills": 0,
              "deaths": 1, "assists": 0, "duration": 900}], {}, {"win": 0, "lose": 1}, [])
        played_html = capture(lambda: render_player_profile(
            {"profile": {"account_id": 1}}, [], {}, played))
        self.assertNotIn("Нет данных от OpenDota", played_html)
        self.assertIn("0%", played_html, "Real zero winrate should remain visible")


if __name__ == "__main__":
    unittest.main(verbosity=2)
