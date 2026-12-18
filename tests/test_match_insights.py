"""Port of tests/test_match_insights.php (match insight regressions)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.core import Request, with_request  # noqa: E402


def capture(render_callable):
    """PHP ob_start()/ob_get_clean() around an out()-based renderer."""
    request = Request("GET", "/test", "", {}, {}, b"", [])
    with_request(request, render_callable)
    return request.body()


class MatchInsightTests(unittest.TestCase):
    def test_participation_rules(self):
        from src.components.tabs.teamfights import teamfight_player_participated

        self.assertFalse(teamfight_player_participated(
            {"gold_delta": 100, "xp_delta": 500, "healing": 800, "buybacks": 1,
             "ability_uses": {"farm": 9}, "item_uses": {"tango": 2}}),
            "Passive income, self-healing and generic casts do not establish participation")
        self.assertTrue(teamfight_player_participated({"damage_taken": 10}),
                        "Victim with no outgoing damage is included")
        self.assertTrue(teamfight_player_participated({"participated": True, "combat_healing": 80}),
                        "Confirmed healer is included")
        self.assertFalse(teamfight_player_participated({"participated": False, "damage": 100}),
                         "Explicit parser flag overrides broad interval totals")

    def test_damage_map_total(self):
        from src.components.tabs.damage import damage_map_total

        self.assertIsNone(damage_map_total([], "damage"), "Missing data is not zero")
        self.assertEqual(damage_map_total({"damage": []}, "damage"), 0, "An explicit empty map is zero")

        heroes = {1: {"name": "npc_dota_hero_one", "localized_name": "Hero One"},
                  2: {"name": "npc_dota_hero_two", "localized_name": "Hero Two"}}
        self.assertEqual(
            damage_map_total(
                {"damage": {"npc_dota_hero_two": 15, "illusion_npc_dota_hero_two": 99}},
                "damage", [{"hero_id": 2}], heroes),
            15, "Hero matrix excludes illusions")

    def test_analyze_teamfight_excludes_inactive(self):
        from src.components.tabs.teamfights import (
            analyze_teamfight,
            build_teamfight_position_index,
            index_players_by_slot_for_teamfights,
        )

        radiant = [{"player_slot": 0, "hero_id": 1, "personaname": "Active Player"}]
        dire = [{"player_slot": 128, "hero_id": 2, "personaname": "Inactive Farmer"}]
        heroes = {1: {"name": "npc_dota_hero_one", "localized_name": "Hero One"},
                  2: {"name": "npc_dota_hero_two", "localized_name": "Hero Two"}}
        slots = index_players_by_slot_for_teamfights(radiant, dire)
        positions = build_teamfight_position_index(radiant, dire)
        fight = {"start": 20, "end": 35, "players": [
            {"participated": True, "damage": 80, "gold_delta": 20},
            {"participated": False, "gold_delta": 900, "healing": 100},
        ]}
        breakdown = analyze_teamfight(fight, 0, slots, positions, heroes)
        self.assertEqual(len(breakdown["participants"]), 1,
                         "Inactive players excluded from the participant list")
        self.assertEqual(breakdown["dire_gold"], 0,
                         "Inactive players do not affect displayed totals")

        html = capture(lambda: __import__(
            "src.components.tabs.teamfights", fromlist=["render_teamfight_card"]
        ).render_teamfight_card(breakdown, heroes))
        self.assertNotIn("Inactive Farmer", html, "Inactive player absent from rendered HTML")
        self.assertIn("Active Player", html, "Active player present in rendered HTML")
        self.assertIn('data-participated="true"', html, "Participation is explicit in markup")

    def test_missing_metrics_stay_unavailable(self):
        from src.components.tabs.damage import render_damage_tab

        heroes = {1: {"name": "npc_dota_hero_one", "localized_name": "Hero One"},
                  2: {"name": "npc_dota_hero_two", "localized_name": "Hero Two"}}
        fallback = capture(lambda: render_damage_tab(
            [{"hero_id": 1, "personaname": "Missing metrics"}], [], heroes))
        self.assertEqual(fallback.count("Нет данных"), 3,
                         "Missing fallback metrics stay unavailable, not zero")
        self.assertNotIn("insight-jump-links", fallback,
                         "Missing-data state has no dead navigation anchors")

    def test_native_damage_reduction(self):
        from src.components.tabs.damage import damage_percent, damage_reduction_metrics

        native = {
            "damage_reduction_source": "replay_team_damage_counters",
            "damage_received_pre_reduction": 131612,
            "damage_received_post_reduction": 58490,
        }
        metrics = damage_reduction_metrics(native)
        self.assertEqual(damage_percent(metrics["pct"]), "55,6 %",
                         "Native counters render the reference percentage")
        self.assertEqual(metrics["prevented"], 73122,
                         "Prevented damage equals before minus after")
        self.assertIsNone(damage_reduction_metrics({}), "Old data is not fabricated")
        self.assertIsNone(
            damage_reduction_metrics({**native, "damage_received_pre_reduction": -1}),
            "Invalid native counters are unavailable")
        self.assertIsNone(
            damage_reduction_metrics({**native, "damage_received_pre_reduction": 0,
                                      "damage_received_post_reduction": 0})["pct"],
            "Zero input has no defined percentage")
        self.assertLess(
            damage_reduction_metrics({**native, "damage_received_pre_reduction": 100,
                                      "damage_received_post_reduction": 120})["pct"], 0,
            "Damage amplification is not clamped")

        heroes = {1: {"name": "npc_dota_hero_one", "localized_name": "Hero One"},
                  2: {"name": "npc_dota_hero_two", "localized_name": "Hero Two"}}
        from src.components.tabs.damage import render_damage_tab

        native_html = capture(lambda: render_damage_tab(
            [{**{"hero_id": 1, "personaname": "Native Player",
                 "damage": {"npc_dota_hero_two": 15}, "damage_taken": []}, **native}],
            [], heroes))
        self.assertIn("55,6 %", native_html) and self.assertIn("131 612", native_html) \
            and self.assertIn("73 122", native_html), \
            "Native before, prevented and percentage all reach HTML"

    def test_teamfight_details(self):
        from src.components.tabs.teamfights import (
            analyze_teamfight,
            build_teamfight_position_index,
            index_players_by_slot_for_teamfights,
            normalize_teamfight_actions,
            render_teamfight_card,
            teamfight_action_icon,
        )

        heroes = {1: {"name": "npc_dota_hero_one", "localized_name": "Hero One"},
                  2: {"name": "npc_dota_hero_two", "localized_name": "Hero Two"}}
        radiant = [{"player_slot": 0, "hero_id": 1, "personaname": "Active Player"}]
        dire = [{"player_slot": 128, "hero_id": 2, "personaname": "Inactive Farmer"}]
        slots = index_players_by_slot_for_teamfights(radiant, dire)
        positions = build_teamfight_position_index(radiant, dire)
        fight = {"start": 20, "end": 35, "players": [
            {"participated": True, "damage": 80, "gold_delta": 20},
            {"participated": False, "gold_delta": 900, "healing": 100},
        ]}
        breakdown = analyze_teamfight(fight, 0, slots, positions, heroes)
        self.assertIsNone(breakdown["participants"][0]["damage_taken"],
                          "Missing fight incoming damage stays unavailable")

        chronology = {"start": 20, "end": 35, "actions_version": 1, "actions": [
            {"time": 21, "sequence": 8, "slot": 1, "kind": "ability",
             "key": "dragon_knight_breathe_fire", "target_slot": 0},
            {"time": 21, "sequence": 7, "slot": 1, "kind": "item", "key": "blink", "target_slot": None},
            {"time": 40, "sequence": 9, "slot": 1, "kind": "item", "key": "blink"},
            {"time": 21, "sequence": 10, "slot": 1, "kind": "item", "key": "<script>"},
        ]}
        normalized = normalize_teamfight_actions(chronology, {0: 0, 1: 128})
        self.assertEqual(len(normalized), 2,
                         "Chronology bounded by episode; equal-second source order retained")
        self.assertEqual(normalized[0]["key"], "blink",
                         "Chronology bounded by episode; equal-second source order retained")
        self.assertEqual(normalized[1]["slot"], 128, "Chronology maps positional slots to real players")
        self.assertEqual(normalized[1]["target_slot"], 0,
                         "Chronology maps positional slots to real players")
        self.assertIsNone(normalize_teamfight_actions([], []),
                          "Aggregate-only legacy data is not an invented chronology")

        html = capture(lambda: render_teamfight_card(breakdown, heroes))
        self.assertIn("Для времени и последовательности нужен повторный разбор", html,
                      "Legacy chronology has a reprocessing explanation")

        icon = teamfight_action_icon("blink", "item", [], 2)
        self.assertIn("items/blink.png", icon, "Item icons retain use counts")
        self.assertIn("×2", icon, "Item icons retain use counts")

        active = analyze_teamfight(
            {**chronology, "players": [
                {"participated": True, "damage_taken": 0, "damage": 80},
                {"participated": True, "damage_taken": 80, "damage": 0},
            ]},
            0, slots, positions, heroes)
        self.assertIsNotNone(active["participants"][0]["damage_taken"],
                             "Explicit zero incoming damage is available")

        new_html = capture(lambda: render_teamfight_card(active, heroes))
        self.assertIn('data-sequence="7"', new_html, "Actual source sequence reaches HTML")
        self.assertIn('data-sequence="8"', new_html, "Actual source sequence reaches HTML")
        self.assertIn("Получено", new_html, "Incoming damage and team share reach table")
        self.assertIn("100% команды", new_html, "Incoming damage and team share reach table")
        self.assertNotIn("Частые действия", new_html, "Obsolete spacious action summaries removed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
