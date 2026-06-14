#!/usr/bin/env python3
"""Single source of truth for animation tagging.

Reads the full Supabase roster (.planning/roster-full.json) and emits:
  - .planning/family-archetype-map.json   (reference for the HTML map)
  - migrations/0002_seed_animation_tags.sql (family bulk-tag + feature overrides + MVP publish)

Does NOT touch the database. Run the SQL via Supabase only after sign-off.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROSTER = ROOT / ".planning" / "roster-full.json"

# ---- Archetype default motion ------------------------------------------------
# flight · takeoff · gait · forage  (vocabulary from animation-behaviour-taxonomy.html)
ARCH = {
    "A_strider":        ("direct",        "crouch_climb",   "walk",          "ground_peck"),
    "B_perch_hunter":   ("drop_glide",    "tip_forward",    "none",          "plunge"),
    "C_parrot_climber": ("undulating",    "lean_drop",      "climb",         "clamber"),
    "D_flitter":        ("bounding",      "light_pop",      "hop",           "sally"),
    "G_cockatoo":       ("deep_buoyant",  "heave_screech",  "waddle",        "ground_forage"),
    "H_trunk_climber":  ("undulating",    "lean_drop",      "trunk_climb",   "bark_glean"),
    "I_wader":          ("floppy_direct", "heave",          "stalk_walk",    "probe"),
    "J_swimmer":        ("direct_heavy",  "heave",          "paddle",        "dabble"),
    "K_aerialist":      ("continuous",    "launch",         "shuffle",       "hawk"),
    "L_skulker":        ("weak_whirr",    "light_pop",      "creep",         "ground_glean"),
    "M_gleaner":        ("flit",          "light_pop",      "hop",           "foliage_glean"),
    "N_dove":           ("whirr_glide",   "clatter",        "walk_bob",      "ground_peck"),
    "O_honeyeater":     ("direct",        "light_pop",      "hop",           "nectar_probe"),
    "P_raptor":         ("soar",          "heave",          "none",          "stoop"),
    "Q_groundfowl":     ("burst_flush",   "explosive",      "walk_scratch",  "scratch"),
}

# ---- Family -> (archetype, launch_phase) -------------------------------------
# launch_phase: 1 land/backyard · 2 shore&wetland · 3 rainforest · 0 parked (pelagic/arid/exotic)
FAMILY = {
    "Woodswallows, Bellmagpies, and Allies": ("A_strider", 1),
    "Crows, Jays, and Magpies":              ("A_strider", 1),
    "Old World Orioles":                     ("D_flitter", 1),
    "Larks":                                 ("A_strider", 1),
    "Wagtails and Pipits":                   ("A_strider", 1),
    "Thrushes and Allies":                   ("A_strider", 1),
    "Starlings":                             ("A_strider", 1),
    "Old World Sparrows":                    ("A_strider", 1),
    "Australo-Papuan Bellbirds":             ("A_strider", 1),
    "Pseudo-Babblers":                       ("A_strider", 1),
    "White-winged Chough and Apostlebird":   ("A_strider", 1),
    "Honeyeaters":                           ("O_honeyeater", 1),
    "Old World Parrots":                     ("C_parrot_climber", 1),
    "New World and African Parrots":         ("C_parrot_climber", 1),
    "Cockatoos":                             ("G_cockatoo", 1),
    "Fairywrens":                            ("D_flitter", 1),
    "Australasian Robins":                   ("D_flitter", 1),
    "Fantails":                              ("D_flitter", 1),
    "Monarch Flycatchers":                   ("D_flitter", 1),
    "Whistlers and Allies":                  ("D_flitter", 1),
    "Cuckooshrikes":                         ("D_flitter", 1),
    "Cuckoos":                               ("D_flitter", 1),
    "White-eyes, Yuhinas, and Allies":       ("D_flitter", 1),
    "Bulbuls":                               ("D_flitter", 1),
    "Finches, Euphonias, and Allies":        ("D_flitter", 1),
    "Waxbills and Allies":                   ("D_flitter", 1),
    "Thornbills and Allies":                 ("M_gleaner", 1),
    "Pardalotes":                            ("M_gleaner", 1),
    "Flowerpeckers":                         ("M_gleaner", 1),
    "Shrike-tits":                           ("M_gleaner", 1),
    "Australasian Treecreepers":             ("H_trunk_climber", 1),
    "Sittellas":                             ("H_trunk_climber", 1),
    "Pigeons and Doves":                     ("N_dove", 1),
    "Kingfishers":                           ("B_perch_hunter", 1),
    "Frogmouths":                            ("B_perch_hunter", 1),
    "Owlet-nightjars":                       ("B_perch_hunter", 1),
    "Nightjars and Allies":                  ("B_perch_hunter", 1),
    "Owls":                                  ("P_raptor", 1),
    "Barn-Owls":                             ("P_raptor", 1),
    "Hawks, Eagles, and Kites":              ("P_raptor", 1),
    "Falcons and Caracaras":                 ("P_raptor", 1),
    "Swallows":                              ("K_aerialist", 1),
    "Swifts":                                ("K_aerialist", 1),
    "Drongos":                               ("K_aerialist", 1),
    "Bee-eaters":                            ("K_aerialist", 1),
    "Rollers":                               ("K_aerialist", 1),
    "Cassowaries and Emu":                   ("Q_groundfowl", 1),
    "Megapodes":                             ("Q_groundfowl", 1),
    "Pheasants, Grouse, and Allies":         ("Q_groundfowl", 1),
    "New World Quail":                       ("Q_groundfowl", 1),
    "Buttonquail":                           ("Q_groundfowl", 1),
    # --- Launch 2: shore & wetland ---
    "Sandpipers and Allies":                 ("I_wader", 2),
    "Plovers and Lapwings":                  ("I_wader", 2),
    "Stilts and Avocets":                    ("I_wader", 2),
    "Oystercatchers":                        ("I_wader", 2),
    "Thick-knees":                           ("L_skulker", 2),
    "Pratincoles and Coursers":              ("K_aerialist", 2),
    "Painted-Snipes":                        ("I_wader", 2),
    "Jacanas":                               ("I_wader", 2),
    "Herons, Egrets, and Bitterns":          ("I_wader", 2),
    "Ibises and Spoonbills":                 ("I_wader", 2),
    "Storks":                                ("I_wader", 2),
    "Cranes":                                ("I_wader", 2),
    "Ducks, Geese, and Waterfowl":           ("J_swimmer", 2),
    "Magpie Goose":                          ("J_swimmer", 2),
    "Grebes":                                ("J_swimmer", 2),
    "Cormorants and Shags":                  ("J_swimmer", 2),
    "Anhingas":                              ("J_swimmer", 2),
    "Pelicans":                              ("J_swimmer", 2),
    "Rails, Gallinules, and Coots":          ("I_wader", 2),
    "Gulls, Terns, and Skimmers":            ("K_aerialist", 2),
    "Osprey":                                ("P_raptor", 2),
    "Grassbirds and Allies":                 ("L_skulker", 2),
    "Reed Warblers and Allies":              ("L_skulker", 2),
    "Cisticolas and Allies":                 ("L_skulker", 2),
    # --- Launch 3: rainforest ---
    "Lyrebirds":                             ("L_skulker", 3),
    "Bowerbirds":                            ("M_gleaner", 3),
    "Birds-of-Paradise":                     ("M_gleaner", 3),
    "Pittas":                                ("L_skulker", 3),
    "Whipbirds and Wedgebills":              ("L_skulker", 3),
    "Logrunners":                            ("L_skulker", 3),
    "Scrub-birds":                           ("L_skulker", 3),
    "Bristlebirds":                          ("L_skulker", 3),
    "Quail-thrushes and Jewel-babblers":     ("L_skulker", 3),
    # --- Parked: pelagic / arid / exotic ---
    "Shearwaters and Petrels":               ("P_raptor", 0),
    "Albatrosses":                           ("P_raptor", 0),
    "Northern Storm-Petrels":                ("K_aerialist", 0),
    "Southern Storm-Petrels":                ("K_aerialist", 0),
    "Boobies and Gannets":                   ("B_perch_hunter", 0),
    "Frigatebirds":                          ("P_raptor", 0),
    "Tropicbirds":                           ("K_aerialist", 0),
    "Skuas and Jaegers":                     ("P_raptor", 0),
    "Penguins":                              ("J_swimmer", 0),
    "Bustards":                              ("Q_groundfowl", 0),
    "Plains-wanderer":                       ("Q_groundfowl", 0),
    "Ostriches":                             ("Q_groundfowl", 0),
    "Guineafowl":                            ("Q_groundfowl", 0),
    "Weavers and Allies":                    ("D_flitter", 0),
}

# ---- Feature birds: slug -> (hero_behaviour, launch_phase, effort) -----------
FEATURES = {
    "superb_lyrebird":      ("tail_fan_mimicry_dance", 3, "S"),
    "satin_bowerbird":      ("bower_display_wingbuzz", 3, "S"),
    "paradise_riflebird":   ("wing_circle_shield_dance", 3, "S"),
    "brolga":               ("crane_dance_leap_bow", 2, "S"),
    "australasian_darter":  ("spearfish_wing_dry", 2, "S"),
    "australian_brushturkey": ("mound_rake", 1, "S"),
    "emu":                  ("flightless_run_chicks", 1, "S"),
    "regent_bowerbird":     ("bower_attend", 3, "A"),
    "green_catbird":        ("cat_wail_gape", 3, "A"),
    "eastern_whipbird":     ("whipcrack_duet", 3, "A"),
    "noisy_pitta":          ("ground_hop_snail_anvil", 3, "A"),
    "rainbow_bee_eater":    ("aerial_hawk_prey_bash", 1, "A"),
    "dollarbird":           ("tumble_roll_display", 1, "A"),
    "apostlebird":          ("social_mob_display", 1, "A"),
    "white_winged_chough":  ("social_mob_display", 1, "A"),
    "comb_crested_jacana":  ("lilypad_walk", 2, "A"),
    "black_necked_stork":   ("stalk_bill_clatter", 2, "A"),
    "royal_spoonbill":      ("bill_sweep_plumes", 2, "A"),
    "australasian_bittern": ("sky_point_sway", 2, "A"),
    "black_swan":           ("wing_arch_threat", 1, "A"),
    "tawny_frogmouth":      ("broken_branch_camo", 1, "A"),   # done
    "australian_pelican":   ("pouch_scoop", 1, "A"),          # done
    # parked features
    "malleefowl":           ("mound_tend", 0, "S"),
    "australian_bustard":   ("boom_strut", 0, "S"),
}

# ---- Taxonomy backfill: hand-entered originals that predate the eBird import -
# These 6 had null order/family, so the family-keyed tagging skipped them.
# slug -> (order_name, family_name, family_common_name)
TAXONOMY_FIX = {
    "australian_magpie": ("Passeriformes", "Artamidae",    "Woodswallows, Bellmagpies, and Allies"),
    "galah":             ("Psittaciformes", "Cacatuidae",   "Cockatoos"),
    "nankeen_kestrel":   ("Falconiformes", "Falconidae",    "Falcons and Caracaras"),
    "noisy_miner":       ("Passeriformes", "Meliphagidae",  "Honeyeaters"),
    "rainbow_lorikeet":  ("Psittaciformes", "Psittaculidae", "Old World Parrots"),
    "willie_wagtail":    ("Passeriformes", "Rhipiduridae",  "Fantails"),
}

# ---- Per-slug motion overrides (where a bird differs from its archetype) ------
# slug -> {field: value}.  e.g. kestrel hovers, it does not soar like other raptors.
MOTION_OVERRIDE = {
    "nankeen_kestrel": {"flight": "hover"},
}

# ---- Temperament (0004): how a bird feels about the player --------------------
# The new behaviour layer, orthogonal to movement archetype. 5 types from the
# Maryon-gated behaviour scope. Per-slug for the published set; family-level
# defaults come when later launches publish. bold_curious OVERRIDES flee logic in
# code (approaches a still player instead of fleeing).
#   bold_curious · gregarious · indifferent · wary · skulker
TEMPERAMENT = {
    "superb_fairywren":        "bold_curious",
    "willie_wagtail":          "bold_curious",
    "australian_magpie":       "bold_curious",
    "australian_king_parrot":  "bold_curious",
    "sulphur_crested_cockatoo": "gregarious",
    "galah":                   "gregarious",
    "rainbow_lorikeet":        "gregarious",
    "noisy_miner":             "gregarious",
    "crested_pigeon":          "indifferent",
    "magpie_lark":             "indifferent",
    "laughing_kookaburra":     "indifferent",
    "australian_pelican":      "indifferent",
    "crimson_rosella":         "indifferent",
    "silvereye":               "indifferent",
    "sacred_kingfisher":       "wary",
    "pied_currawong":          "wary",
    "nankeen_kestrel":         "wary",
    "wedge_tailed_eagle":      "wary",
    "masked_lapwing":          "wary",
    "tawny_frogmouth":         "skulker",
}

# Stands its ground and alarm-calls instead of fleeing (warns nearby birds).
ALARM_CALLERS = {"masked_lapwing", "noisy_miner"}

# ---- Idle vocabulary by archetype (0004 backfill) ----------------------------
# The DB idle[] arrays are empty for the published 20; fill them so the behaviour
# states and the artwork brief have a per-bird idle set to draw from. Descriptive
# tokens, scoped to published slugs only (the other 600 stay untouched).
IDLE_BY_ARCH = {
    "A_strider":        ["stand_alert", "ground_peck", "look_around"],
    "B_perch_hunter":   ["perch_scan", "head_swivel"],
    "C_parrot_climber": ["clamber", "preen", "head_tilt"],
    "D_flitter":        ["hop", "tail_flick", "look_around"],
    "G_cockatoo":       ["ground_forage", "crest_ruffle", "preen"],
    "I_wader":          ["stand_one_leg", "probe", "look_around"],
    "J_swimmer":        ["float_preen", "head_dip"],
    "N_dove":           ["walk_bob", "ground_peck"],
    "O_honeyeater":     ["hop", "nectar_probe", "wing_flick"],
    "P_raptor":         ["perch_scan", "rouse"],
}

# ---- MVP-31 publish set (Launch 1 first drop) -------------------------------
MVP_EXISTING = [
    "crested_pigeon","tawny_frogmouth","masked_lapwing","australian_pelican",
    "wedge_tailed_eagle","laughing_kookaburra","sacred_kingfisher",
    "sulphur_crested_cockatoo","australian_king_parrot","crimson_rosella",
    "superb_fairywren","pied_currawong","magpie_lark","silvereye","willie_wagtail",
    "noisy_miner","rainbow_lorikeet","galah","nankeen_kestrel","australian_magpie",
]
MVP_NEW = [
    "new_holland_honeyeater","eastern_spinebill","white_throated_treecreeper",
    "welcome_swallow","gray_fantail","eastern_yellow_robin","gray_butcherbird",
    "maned_duck","pacific_black_duck","rainbow_bee_eater","australian_brushturkey",
]


def sql_arr(items):
    inner = ",".join('"%s"' % i for i in items)
    return "'{%s}'" % inner


def main():
    rows = json.loads(ROSTER.read_text())
    by_slug = {r["slug"]: r for r in rows}
    fams = sorted({(r.get("family_common_name") or "?") for r in rows})

    unmapped = [f for f in fams if f not in FAMILY and f != "?"]
    missing_feat = [s for s in FEATURES if s not in by_slug]
    missing_mvp = [s for s in (MVP_EXISTING + MVP_NEW) if s not in by_slug]

    # reference json
    ref = {
        "archetypes": {k: dict(zip(["flight", "takeoff", "gait", "forage"], v)) for k, v in ARCH.items()},
        "families": {f: {"archetype": a, "launch_phase": p} for f, (a, p) in FAMILY.items()},
        "features": {s: {"behaviour": b, "launch_phase": p, "effort": e} for s, (b, p, e) in FEATURES.items()},
        "mvp_publish": MVP_EXISTING + MVP_NEW,
        "warnings": {"unmapped_families": unmapped, "missing_features": missing_feat, "missing_mvp": missing_mvp},
    }
    (ROOT / ".planning" / "family-archetype-map.json").write_text(json.dumps(ref, indent=2))

    # seed sql
    L = []
    L.append("-- 0002_seed_animation_tags.sql")
    L.append("-- Generated by scripts/gen_animation_tags.py — DO NOT hand-edit.")
    L.append("-- Apply ONLY after 0001 and after sign-off. Wrapped in a transaction.")
    L.append("BEGIN;")
    L.append("")
    L.append("-- 0) Taxonomy backfill for hand-entered originals (null family before eBird import)")
    for s, (order, fam, famc) in TAXONOMY_FIX.items():
        if s not in by_slug:
            L.append("-- WARNING: slug not in DB, skipped: %s" % s)
            continue
        L.append("UPDATE species SET order_name='%s', family_name='%s', family_common_name='%s' WHERE slug='%s';"
                 % (order, fam, famc.replace("'", "''"), s))
    L.append("")
    L.append("-- 1) Bulk-tag archetype + launch_phase by family")
    for f, (a, p) in FAMILY.items():
        fesc = f.replace("'", "''")
        L.append("UPDATE species SET archetype='%s', launch_phase=%s WHERE family_common_name='%s';"
                 % (a, "NULL" if p == 0 else p, fesc))
    L.append("")
    L.append("-- 2) Fill motion defaults from archetype (flight/takeoff/gait/forage)")
    for a, (flight, takeoff, gait, forage) in ARCH.items():
        L.append("UPDATE species SET flight='%s', takeoff='%s', gait=%s, forage='%s' WHERE archetype='%s';"
                 % (flight, takeoff, sql_arr([gait]), forage, a))
    L.append("")
    L.append("-- 2b) Per-slug motion overrides (bird differs from its archetype)")
    for s, fields in MOTION_OVERRIDE.items():
        if s not in by_slug:
            L.append("-- WARNING: slug not in DB, skipped: %s" % s)
            continue
        sets = ", ".join("%s='%s'" % (k, v) for k, v in fields.items())
        L.append("UPDATE species SET %s WHERE slug='%s';" % (sets, s))
    L.append("")
    L.append("-- 3) Feature-bird overrides (hero routine + launch)")
    for s, (b, p, e) in FEATURES.items():
        if s not in by_slug:
            L.append("-- WARNING: slug not in DB, skipped: %s" % s)
            continue
        L.append("UPDATE species SET hero=true, displays=%s, launch_phase=%s WHERE slug='%s';"
                 % (sql_arr([b]), "NULL" if p == 0 else p, s))
    L.append("")
    L.append("COMMIT;")
    (ROOT / "migrations" / "0002_seed_animation_tags.sql").write_text("\n".join(L) + "\n")

    # 0003: MVP publish — HELD until the 11 new birds have curated placeholder art + gameplay fields
    P = []
    P.append("-- 0003_publish_mvp.sql")
    P.append("-- Generated by scripts/gen_animation_tags.py — DO NOT hand-edit.")
    P.append("-- HELD: do NOT run until the 11 new MVP birds have placeholder colours + gameplay fields,")
    P.append("-- or they spawn as broken placeholders on next export.")
    P.append("BEGIN;")
    allmvp = ",".join("'%s'" % s for s in (MVP_EXISTING + MVP_NEW))
    P.append("UPDATE species SET published=true, launch_phase=1 WHERE slug IN (%s);" % allmvp)
    P.append("COMMIT;")
    (ROOT / "migrations" / "0003_publish_mvp.sql").write_text("\n".join(P) + "\n")

    # 0004: temperament layer + idle backfill. ADDITIVE — two new columns, then
    # value backfill on the published set only. The other 600 species stay NULL
    # temperament / alarm_caller=false and untouched idle. Reversible: drop columns.
    missing_temp = [s for s in TEMPERAMENT if s not in by_slug]
    pub = MVP_EXISTING  # the 20 currently-published slugs
    pub_in = ",".join("'%s'" % s for s in pub)
    T = []
    T.append("-- 0004_temperament.sql")
    T.append("-- Generated by scripts/gen_animation_tags.py — DO NOT hand-edit.")
    T.append("-- ADDITIVE: adds temperament + alarm_caller columns, backfills the published 20,")
    T.append("-- fills empty idle[] for the published set. Other species untouched. Reversible:")
    T.append("--   ALTER TABLE species DROP COLUMN temperament, DROP COLUMN alarm_caller;")
    T.append("BEGIN;")
    T.append("")
    T.append("-- 0) New columns (whole table; existing rows get NULL / false)")
    T.append("ALTER TABLE species ADD COLUMN IF NOT EXISTS temperament text;")
    T.append("ALTER TABLE species ADD COLUMN IF NOT EXISTS alarm_caller boolean NOT NULL DEFAULT false;")
    T.append("")
    T.append("-- 1) Temperament per published species")
    for s in pub:
        temp = TEMPERAMENT.get(s)
        if not temp:
            T.append("-- WARNING: no temperament mapped for published slug: %s" % s)
            continue
        alarm = "true" if s in ALARM_CALLERS else "false"
        T.append("UPDATE species SET temperament='%s', alarm_caller=%s WHERE slug='%s';"
                 % (temp, alarm, s))
    T.append("")
    T.append("-- 2) Backfill empty idle[] from archetype (published set only, never overwrites)")
    for a, idles in IDLE_BY_ARCH.items():
        T.append("UPDATE species SET idle=%s WHERE archetype='%s' AND slug IN (%s) "
                 "AND (idle IS NULL OR cardinality(idle)=0);" % (sql_arr(idles), a, pub_in))
    T.append("")
    T.append("COMMIT;")
    (ROOT / "migrations" / "0004_temperament.sql").write_text("\n".join(T) + "\n")

    print("families mapped:", len(FAMILY), "of", len(fams))
    print("MISSING temperament slugs:", missing_temp or "none")
    print("wrote migrations/0004_temperament.sql")
    print("UNMAPPED families:", unmapped or "none")
    print("MISSING feature slugs:", missing_feat or "none")
    print("MISSING mvp slugs:", missing_mvp or "none")
    print("wrote .planning/family-archetype-map.json")
    print("wrote migrations/0002_seed_animation_tags.sql")


if __name__ == "__main__":
    main()
