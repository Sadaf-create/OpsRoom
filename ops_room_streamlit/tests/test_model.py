"""Checks that the model gives the figures in the facilitator guide.

Run from the project folder:  python tests/test_model.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ops_room.model import best_plans, continuity, health, risk_table  # noqa: E402


def main() -> None:
    assert continuity(health("gnss", 6)) == 57
    assert continuity(health("gs", 6)) == 85
    assert continuity(health("compound", 6)) == 59
    assert best_plans("gnss", 1)[0] == (87, ("ptp", "manual", "comms"))
    assert best_plans("compound", 1)[0] == (78, ("ptp", "manual", "comms"))
    assert best_plans("gs", 1)[0][0] == 99
    assert continuity(health("compound", 6, {"ptp", "radio", "power"})) == 59
    top = risk_table("gnss")[0]
    assert (top["id"], top["risk"]) == ("field", 59)
    print("All model checks passed.")


if __name__ == "__main__":
    main()
