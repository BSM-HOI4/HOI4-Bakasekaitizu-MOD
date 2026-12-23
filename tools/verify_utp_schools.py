"""Regression checks for delayed UTP marriage and diplomatic-play events."""

from itertools import product
from pathlib import Path

from verify_london_scenario import LOC, parse, scalar, values, walk

MOD = Path(__file__).resolve().parents[1] / "bakasekai"


def load(name):
    return parse((MOD / name).read_text(encoding="utf-8-sig"))


def one(nodes, key):
    found = values(nodes, key)
    assert len(found) == 1, (key, len(found))
    return found[0]


def verify_marriages(decisions, triggers, options, effects):
    # Both decisions must lock each other while either type of reply is pending.
    pending = one(triggers, "bsm_ck_no_pending_proposal")
    assert {one(n, "has_country_flag") for n in values(pending, "NOT")} == {
        "bsm_ck_courtship_pending", "bsm_ck_embassy_pending",
    }
    for decision in ("bsm_ck_propose_marriage", "bsm_ck_utp_overseas_embassy"):
        body = one(decisions, decision)
        available = list(walk(one(body, "available")))
        assert one(available, "bsm_ck_no_pending_proposal") == "yes"
        assert one(available, "bsm_ck_has_spouse_slot") == "yes"
        assert one(list(walk(one(body, "visible"))), "bsm_ck_has_spouse_slot") == "yes"

    # Check capacity at acceptance, including proposals sent before a slot filled.
    cap = one(triggers, "bsm_ck_has_spouse_slot")
    test, = one(one(cap, "NOT"), "check_variable")
    assert (test.key, test.op) == ("bsm_ck_spouses^num", ">")
    pair = one(triggers, "bsm_ck_can_marry_root")
    assert one(pair, "bsm_ck_has_spouse_slot") == "yes"
    assert one(one(pair, "ROOT"), "bsm_ck_has_spouse_slot") == "yes"
    for own, other in product(range(5), repeat=2):
        valid = own <= int(test.value) and other <= int(test.value)
        assert valid == (own < 3 and other < 3), (own, other)

    cases = [
        ("1", "proposal", "FROM", ("ck", "vic", "eu", "stellaris", "hoi"), "from"),
        ("61", "embassy", "event_target:bsm_ck_outremer", ("a", "b", "c"), "outremer"),
    ]
    for event, kind, partner, answers, suffix in cases:
        guard = "bsm_ck_can_accept_" + kind
        cancel = "bsm_ck_lapse_" + kind
        assert one(one(one(triggers, guard), partner), "bsm_ck_can_marry_root") == "yes"
        if kind == "embassy":
            assert one(one(triggers, guard), "bsm_ck_utp_has_outremer_court") == "no"
        fallback = options[event + ".lapsed"]
        assert one(one(fallback, "trigger"), guard) == "no"
        assert one(fallback, cancel) == "yes"
        assert "bsm_ck_" + ("embassy" if kind == "embassy" else "courtship") + "_pending" in (
            values(walk(one(effects, cancel)), "clr_country_flag")
        )
        for answer in answers:
            opt = options[event + "." + answer]
            assert one(one(opt, "trigger"), guard) == "yes"
            # No success rewards or callback may sit outside the guarded effect.
            assert {n.key for n in opt} == {"name", "trigger", "if", "else", "ai_chance"}
            branch = one(opt, "if")
            assert one(one(branch, "limit"), guard) == "yes"
            assert one(branch, "bsm_ck_marry_root_and_" + suffix) == "yes"
            assert one(one(opt, "else"), cancel) == "yes"
    print("PASS 25 capacity pairs, both pending locks, 8 acceptance paths and both cancellations")


def verify_intervention(decisions, effects, events, options):
    reset = "bsm_vic_clear_intervention"
    waiting = "bsm_vic_waiting_for_gp"
    support = {"a": "bsm_vic_gp_backed@FROM", "b": "bsm_vic_gp_supports_me@FROM"}
    cleared = set(values(one(effects, reset), "clr_country_flag"))
    assert cleared == set(support.values()) | {waiting + "@FROM"}
    for demand in ("market", "protectorate"):
        start = one(one(decisions, "bsm_vic_demand_" + demand), "complete_effect")
        assert one(list(walk(start)), reset) == "yes"
    for end in ("21.a", "23.a", "23.b"):
        assert one(options[end], reset) == "yes", end

    # The rejected demand's ROOT becomes FROM in the major's reply and final choice.
    reject = one(options["20.b"], "hidden_effect")
    challenger = next(n for n in values(reject, "FROM") if scalar(n, "save_event_target_as"))
    assert one(challenger, "save_event_target_as") == "bsm_vic_challenger"
    window = one(challenger, "set_country_flag")
    assert one(window, "flag") == waiting + "@ROOT"
    final = next(e for e in values(walk(reject), "country_event") if one(e, "id") == "bsm_school.23")
    assert one(window, "days") == one(final, "days") == "14"
    scope = "event_target:bsm_vic_challenger"
    for side, flag in support.items():
        reply = one(options["22." + side], "if")
        assert one(one(one(reply, "limit"), scope), "has_country_flag") == waiting + "@FROM"
        assert one(one(one(reply, scope), "set_country_flag"), "flag") == flag
    assert not values(walk(options["22.c"]), "set_country_flag")
    for nodes in (values(events["bsm_school.23"], "desc"), [one(options["23.a"], "ai_chance")]):
        reads = {f for n in nodes for f in values(walk(n), "has_country_flag")}
        assert reads == set(support.values()), reads
    print("PASS both demands, support for either side, neutrality, deadline and all 3 exits")


def main():
    decisions = one(load("common/decisions/bsm_school_decisions.txt"), "bsm_school_diplomacy_category")
    triggers = load("common/scripted_triggers/bsm_school_triggers.txt")
    effects = load("common/scripted_effects/bsm_school_effects.txt")
    events = {one(e, "id"): e for e in values(load("events/bsm_school_events.txt"), "country_event")}
    options = {one(o, "name").removeprefix("bsm_school."): o
               for e in events.values() for o in values(e, "option")}
    for language in ("japanese", "english"):
        loc = MOD / "localisation" / language / f"bsm_school_l_{language}.yml"
        keys = LOC.findall(loc.read_text(encoding="utf-8-sig"))
        for key in ("bsm_school.1.lapsed", "bsm_school.61.lapsed"):
            assert keys.count(key) == 1, (language, key)
    verify_marriages(decisions, triggers, options, effects)
    verify_intervention(decisions, effects, events, options)


if __name__ == "__main__":
    main()
