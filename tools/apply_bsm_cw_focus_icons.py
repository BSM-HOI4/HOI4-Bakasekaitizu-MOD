#!/usr/bin/env python3
"""Assign thematic, verified native/R56 + custom GFX_BSM_cw_* NF icons to all 14 Commonwealth trees.

Preserves untouched legacy focuses (AST_sew_*, HRH_focus_*, original POS focuses) and all other focus fields.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "bakasekai"

FILE_CONFIGS = [
    ("GBR", "britain.txt", None),
    ("LON", "london.txt", None),
    ("CAN", "canada.txt", None),
    ("ZAF", "south_africa.txt", None),
    ("AST", "AST_second_emu_war.txt", "AST_cw_"),
    ("HRH", "HRH_First.txt", "HRH_cw_"),
    ("IND", "IND_bsm_shared.txt", "IND_cw_"),
    ("IND", "india_bsm_commonwealth.txt", "IND_cw_"),
    ("ERO", "eromanga.txt", None),
    ("MDV", "maldives.txt", None),
    ("JEY", "jersey.txt", None),
    ("GGY", "guernsey.txt", None),
    ("GIB", "gibraltar.txt", None),
    ("IRE", "ireland.txt", None),
    ("POS", "POS.txt", "POS_cw_"),
]

# Explicit 1-to-1 thematic icon assignment for every focus (366 focuses total, 100% unique within every nation)
ASSIGNMENTS: dict[str, dict[str, str]] = {
    "GBR": {
        "GBR_address_book": "GFX_goal_ENG_lady_britannia",
        "GBR_westminster_authority": "GFX_BSM_cw_gbr_charter",
        "GBR_charts_and_treasury": "GFX_goal_generic_economics_reform",
        "GBR_dominion_circular": "GFX_goal_generic_foreign_diplomacy",
        "GBR_two_londons": "GFX_goal_tfv_sever_ties_with_uk",
        "GBR_dominion_charter": "GFX_goal_constitution",
        "GBR_bridges_and_representation": "GFX_goal_generic_citizens",
        "GBR_dublin_conference": "GFX_goal_generic_peaceful_diplomacy",
        "GBR_free_commonwealth": "GFX_focus_generic_self_management",
        "GBR_imperial_conference": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "GBR_representative_seats": "GFX_goal_generic_democracy",
        "GBR_common_budget": "GFX_goal_generic_banking",
        "GBR_voluntary_federation": "GFX_focus_eng_imperial_federation",
        "GBR_review_privileges": "GFX_goal_generic_repeal_opressive_law",
        "GBR_dominion_oversight": "GFX_goal_centralize_power",
        "GBR_northern_security": "GFX_focus_ENG_home_defense",
        "GBR_crown_reintegration": "GFX_focus_eng_bring_the_dominions_back_into_the_fold",
        "GBR_home_budget": "GFX_goal_generic_business_bills",
        "GBR_island_self_government": "GFX_goal_generic_internal_democracy",
        "GBR_disperse_capital": "GFX_focus_generic_public_works_A",
        "GBR_return_london": "GFX_BSM_cw_pact_gbr_lon",
        "GBR_city_treasury_compact": "GFX_goal_stock_exchange",
        "GBR_midlands_investment": "GFX_focus_generic_industry_1",
        "GBR_northern_industry": "GFX_goal_generic_strenght_through_industry",
        "GBR_port_railways": "GFX_goal_generic_train",
        "GBR_merchant_shipbuilding": "GFX_focus_generic_shipbuilding",
        "GBR_renew_trade": "GFX_goal_generic_deals",
        "GBR_admiralty_review": "GFX_goal_ENG_coa_navy",
        "GBR_atlantic_escorts": "GFX_BSM_cw_gbr_atlantic_citadel",
        "GBR_irish_sea_patrol": "GFX_goal_coastal_navy",
        "GBR_global_anchorages": "GFX_1_6_goal_ENG_service_overseas",
        "GBR_home_air_defence": "GFX_goal_ENG_coa_air_force",
        "GBR_expeditionary_standards": "GFX_goal_ENG_coa_army",
        "GBR_joint_landing_exercises": "GFX_goal_generic_amphibious_assault",
        "GBR_two_island_defence": "GFX_goal_generic_city_chain_forts",
        "GBR_dover_question": "GFX_goal_ENG_reassess_continental_commitments",
        "GBR_channel_navigation": "GFX_goal_sea_navy",
        "GBR_demand_dover": "GFX_goal_ENG_prevent_a_continental_hegemony",
        "GBR_island_charters": "GFX_goal_ENG_steady_as_she_goes",
        "GBR_gibraltar_gateway": "GFX_BSM_cw_pact_gib_gbr",
        "GBR_ocean_waystations": "GFX_focus_generic_cruiser2",
        "GBR_1940_crown_transition": "GFX_focus_eng_god_save_the_king",
        "GBR_dual_readiness_act": "GFX_goal_ENG_imperial_conscription",
        "GBR_commonwealth_1940_summit": "GFX_focus_eng_move_to_secure_the_dominions",
        "GBR_sterling_bsm_stabilization": "GFX_goal_generic_gold",
        "GBR_mid_century_welfare_plan": "GFX_goal_medicine",
        "GBR_imperial_radar_and_computing": "GFX_focus_generic_cryptologic_bomb",
        "GBR_imperial_convoy_grid": "GFX_goal_liberty_ships",
        "GBR_jet_and_carrier_doctrine": "GFX_goal_carrier",
        "GBR_shadow_factory_conversion": "GFX_goal_generic_underground_factories",
        "GBR_global_air_corridors": "GFX_goal_generic_airport",
        "GBR_tube_alloys_initiative": "GFX_goal_generic_nuclear_energy",
        "GBR_ancient_archive_desk": "GFX_goal_generic_secret_documents",
        "GBR_1945_great_reckoning": "GFX_goal_changing_times",
        "GBR_second_shiga_monetary_accord": "GFX_focus_generic_treaty",
        "GBR_postwar_colonial_settlement": "GFX_focus_eng_decolonization",
        "GBR_british_atomic_deterrent": "GFX_goal_proving_grounds",
        "GBR_polar_and_anomaly_watch": "GFX_BSM_cw_gbr_anomaly",
        "GBR_national_health_and_science": "GFX_goal_generic_education",
        "GBR_commonwealth_1950_charter": "GFX_BSM_cw_gbr_new_commonwealth",
        "GBR_v_bomber_and_guided_weapons": "GFX_goal_generic_air_strategic_bomber_new",
        "GBR_ancient_diplomacy_protocol": "GFX_goal_generic_foreign_diplomacy2",
        "GBR_1950_midcentury_horizon": "GFX_focus_research2",
        "GBR_festival_of_britain": "GFX_focus_generic_the_giant_wakes",
        "GBR_new_elizabethan_coronation": "GFX_focus_generic_royal_wedding",
        "GBR_jet_age_waystations": "GFX_BSM_cw_gbr_jet_horizon",
        "GBR_waystation_crisis_1954": "GFX_focus_eng_global_defense",
        "GBR_sovereign_ancient_shield": "GFX_goal_generic_fortification",
        "GBR_1955_commonwealth_summit": "GFX_focus_eng_unite_the_anglosphere",
        "GBR_1956_address_book_completed": "GFX_focus_eng_the_sun_never_sets",
        "GBR_space_and_anomaly_horizon": "GFX_goal_generic_double_research",
    },
    "LON": {
        "LON_fundamentals": "GFX_focus_generic_industry_2",
        "LON_financial_hub": "GFX_BSM_cw_lon_city_treasury",
        "LON_commonwealth_relations": "GFX_BSM_cw_pact_gbr_lon",
        "LON_ts_census": "GFX_goal_generic_secret_documents",
        "LON_ts_bridge_conference": "GFX_focus_generic_public_works_A",
        "LON_ts_constitution": "GFX_goal_constitution",
        "LON_ts_bridge_engineers": "GFX_goal_generic_construction_tools",
        "LON_global_influence": "GFX_goal_generic_foreign_diplomacy",
        "LON_ts_credit_exports": "GFX_goal_stock_exchange",
        "LON_celtic_unification": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "LON_ts_accord_charter": "GFX_focus_generic_treaty",
        "LON_ts_republic_trade": "GFX_BSM_cw_pact_ire_lon",
        "LON_ts_city_charter": "GFX_BSM_cw_lon_charter",
        "LON_ts_hardline_mandate": "GFX_goal_centralize_power",
        "LON_ts_independence": "GFX_goal_tfv_sever_ties_with_uk",
        "LON_ts_two_londons": "GFX_goal_generic_forceful_treaty",
        "LON_ts_accord_atlantic_bank": "GFX_goal_generic_banking",
        "LON_ts_republic_thames_corridor": "GFX_goal_generic_train",
        "LON_ts_city_offshore_haven": "GFX_goal_generic_gold",
        "LON_ts_hardline_isles_doctrine": "GFX_BSM_cw_lon_city_guard",
        "LON_ts_bridge_century_overhaul": "GFX_goal_generic_road2",
        "LON_ts_wartime_or_cold_clearinghouse": "GFX_goal_generic_economics_reform",
        "LON_ts_guildhall_charter_1943": "GFX_goal_generic_democracy",
        "LON_ts_atlantic_maritime_exchange": "GFX_BSM_cw_lon_thames_docks",
        "LON_ts_1945_post_crisis_ledger": "GFX_goal_changing_times",
        "LON_ts_permanent_mayoralty_reform": "GFX_goal_generic_citizens",
        "LON_ts_eurodollar_clearing": "GFX_goal_generic_business_bills",
        "LON_ts_ancient_artifact_exchange": "GFX_goal_generic_double_research",
        "LON_ts_1950_city_renaissance": "GFX_BSM_cw_lon_mayor_renaissance",
        "LON_ts_jet_age_hub": "GFX_goal_generic_air_jet_new",
        "LON_ts_commonwealth_reserve_bank": "GFX_goal_generic_deals",
        "LON_ts_awakened_risk_underwriting": "GFX_BSM_cw_lon_anomaly",
        "LON_ts_1955_bridge_jubilee": "GFX_goal_generic_peaceful_diplomacy",
        "LON_ts_1956_capital_of_the_half_century": "GFX_focus_generic_the_giant_wakes",
    },
    "CAN": {
        "CAN_cw_westminster_statute": "GFX_BSM_cw_can_charter",
        "CAN_cw_loyal_dominion": "GFX_goal_CAN_maple_leaf",
        "CAN_cw_north_american_course": "GFX_Goal_CAN_canada_united",
        "CAN_cw_federal_unity_bill": "GFX_goal_tfv_can_compromise_with_quebec",
        "CAN_cw_king_cabinet_mandate": "GFX_goal_CAN_parliament",
        "CAN_cw_national_resources_mobilization": "GFX_goal_CAN_depression_recovery",
        "CAN_cw_st_laurent_transition": "GFX_goal_generic_democracy",
        "CAN_cw_newfoundland_confederation": "GFX_goal_CAN_newfoundland_labrador",
        "CAN_cw_northern_vision_1955": "GFX_goal_northern_lights",
        "CAN_cw_1956_arctic_atlantic_power": "GFX_goal_CAN_tovictory",
        "CAN_cw_crown_corporations": "GFX_goal_r56_CAN_industry",
        "CAN_cw_yukon_and_shield_mining": "GFX_goal_CAN_aluminium_company",
        "CAN_cw_rail_and_st_lawrence": "GFX_goal_CAN_cpr",
        "CAN_cw_munitions_and_supply": "GFX_goal_CAN_inglis",
        "CAN_cw_alberta_energy_corridor": "GFX_goal_CAN_imperial_oil",
        "CAN_cw_national_research_council": "GFX_goal_CAN_NUP",
        "CAN_cw_chalk_river_nuclear": "GFX_goal_CAN_montreal_lab",
        "CAN_cw_sterling_dollar_bridge": "GFX_goal_CAN_budget",
        "CAN_cw_seaway_and_uranium_boom": "GFX_goal_CAN_uranium_mining",
        "CAN_cw_army_reorganization": "GFX_goal_CAN_coa_army",
        "CAN_cw_armored_and_arctic_corps": "GFX_goal_CAN_ram_tank",
        "CAN_cw_royal_canadian_navy": "GFX_goal_CAN_coa_navy",
        "CAN_cw_north_atlantic_escort": "GFX_goal_CAN_degaussing",
        "CAN_cw_air_training_plan": "GFX_goal_CAN_coa_air_force",
        "CAN_cw_rcaf_long_range_wings": "GFX_goal_CAN_fairchild",
        "CAN_cw_combined_dominion_staff": "GFX_goal_CAN_pjnd",
        "CAN_cw_avro_jet_interceptors": "GFX_goal_generic_air_jet_new",
        "CAN_cw_london_ottawa_pact": "GFX_BSM_cw_pact_can_gbr",
        "CAN_cw_city_financial_channel": "GFX_goal_CAN_budget2",
        "CAN_cw_arctic_sovereignty_patrols": "GFX_goal_CAN_commando",
        "CAN_cw_north_pole_frontier_watch": "GFX_BSM_cw_can_anomaly",
        "CAN_cw_dew_line_defense": "GFX_goal_CAN_CAMP_X",
        "CAN_cw_awakened_age_stance": "GFX_goal_CAN_our_own_alliance",
    },
    "ZAF": {
        "ZAF_cw_cape_parliament_crisis": "GFX_goal_SAF_flag",
        "ZAF_cw_smuts_constitutional_path": "GFX_goal_constitution",
        "ZAF_cw_multiracial_civic_reform": "GFX_goal_SAF_pnp",
        "ZAF_cw_cape_fortress_autonomy": "GFX_goal_SAF_flag_transvaal",
        "ZAF_cw_transvaal_natal_compact": "GFX_BSM_cw_zaf_charter",
        "ZAF_cw_emergency_mobilization_act": "GFX_focus_generic_grand_mobilization",
        "ZAF_cw_postwar_union_statute": "GFX_goal_generic_election",
        "ZAF_cw_1956_cape_guardian": "GFX_goal_generic_democracy",
        "ZAF_cw_witwatersrand_mines": "GFX_BSM_cw_zaf_witwatersrand_gold",
        "ZAF_cw_iscor_heavy_industry": "GFX_focus_generic_steel",
        "ZAF_cw_cape_natal_ports": "GFX_focus_generic_shipbuilding",
        "ZAF_cw_pretoria_university_research": "GFX_goal_generic_education",
        "ZAF_cw_uranium_and_sasol": "GFX_goal_refining",
        "ZAF_cw_union_defence_force": "GFX_goal_SAF_cape_corps",
        "ZAF_cw_bushveld_mechanized_brigades": "GFX_goal_mechanized_offensive",
        "ZAF_cw_simons_town_dockyard": "GFX_BSM_cw_zaf_simons_town_fleet",
        "ZAF_cw_south_atlantic_destroyers": "GFX_focus_generic_destroyer",
        "ZAF_cw_saaf_long_range_wings": "GFX_goal_generic_air_naval_bomber2_new",
        "ZAF_cw_cape_jet_patrols": "GFX_goal_generic_air_jet_new",
        "ZAF_cw_cape_integrated_command": "GFX_goal_generic_army_elite",
        "ZAF_cw_indian_ocean_commonwealth": "GFX_BSM_cw_pact_zaf_gbr",
        "ZAF_cw_cape_route_accords": "GFX_goal_generic_foreign_diplomacy",
        "ZAF_cw_southern_ocean_telemetry": "GFX_BSM_cw_zaf_anomaly",
        "ZAF_cw_spl_maritime_buffer": "GFX_goal_tfv_saf_secure_interests_in_africa",
        "ZAF_cw_southern_hemisphere_bastion": "GFX_goal_generic_national_defense_fund",
    },
    "AST": {
        "AST_cw_hobart_federal_senate": "GFX_BSM_cw_ast_charter",
        "AST_cw_maritime_federation_path": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "AST_cw_mainland_reclamation_vow": "GFX_goal_AST_australia_first",
        "AST_cw_curtin_national_charter": "GFX_goal_AST_john_curtin",
        "AST_cw_chifley_postwar_cabinet": "GFX_goal_AST_end_white_australia",
        "AST_cw_pacific_security_pact_1951": "GFX_focus_generic_treaty",
        "AST_cw_harold_holt_1953": "GFX_goal_AST_dreams_of_a_republic",
        "AST_cw_1956_southern_cross_commonwealth": "GFX_goal_generic_democracy",
        "AST_cw_tasmania_hydro_grid": "GFX_goal_power_plant",
        "AST_cw_new_guinea_and_indian_ports": "GFX_focus_generic_shipbuilding",
        "AST_cw_hobart_science_council": "GFX_goal_generic_education",
        "AST_cw_woomera_and_jet_testing": "GFX_goal_generic_nuclear_energy",
        "AST_cw_island_amphibious_corps": "GFX_goal_AST_coa_army",
        "AST_cw_royal_australian_fleet": "GFX_goal_AST_coa_navy",
        "AST_cw_raaf_coral_sea_wings": "GFX_goal_AST_coa_air_force",
        "AST_cw_tasman_joint_command": "GFX_focus_AST_never_gallipoli",
        "AST_cw_south_seas_commonwealth_ties": "GFX_BSM_cw_pact_ast_hrh",
        "AST_cw_macquarie_antarctic_watch": "GFX_BSM_cw_ast_anomaly",
        "AST_cw_spl_south_polar_embassy": "GFX_goal_generic_foreign_diplomacy",
        "AST_cw_diego_garcia_reunion_trade": "GFX_goal_generic_liberty",
        "AST_cw_tasman_tank_brigades": "GFX_goal_AST_dingo_scout_car",
        "AST_cw_sabre_jet_squadrons": "GFX_goal_generic_air_jet_new",
        "AST_cw_non_aligned_pacific_shield": "GFX_focus_AST_rats_tobruk",
    },
    "HRH": {
        "HRH_cw_principality_constitution": "GFX_BSM_cw_hrh_charter",
        "HRH_cw_royal_commonwealth_envoy": "GFX_focus_generic_monarchy_1",
        "HRH_cw_sovereign_micronation_charter": "GFX_focus_generic_self_management",
        "HRH_cw_casley_dynastic_continuity": "GFX_focus_generic_royal_wedding",
        "HRH_cw_postwar_secession_recognition": "GFX_BSM_cw_pact_ast_hrh",
        "HRH_cw_1956_principality_jubilee": "GFX_goal_generic_peaceful_diplomacy",
        "HRH_cw_wheat_quota_rebellion": "GFX_BSM_cw_hrh_wheat_stamps",
        "HRH_cw_royal_mint_and_stamps": "GFX_goal_generic_gold",
        "HRH_cw_outback_iron_and_mineral": "GFX_goal_generic_mining_iron",
        "HRH_cw_nain_institute_of_science": "GFX_goal_generic_education",
        "HRH_cw_offshore_registry_50s": "GFX_goal_generic_banking",
        "HRH_cw_outback_armored_cars": "GFX_goal_generic_armored_car_offensive",
        "HRH_cw_desert_artillery_fortress": "GFX_BSM_cw_hrh_outback_rangers",
        "HRH_cw_royal_hutt_air_wing": "GFX_goal_generic_air_fighter2_new",
        "HRH_cw_indian_ocean_patrol_flotsam": "GFX_goal_coastal_navy",
        "HRH_cw_micronation_summit": "GFX_goal_generic_foreign_diplomacy",
        "HRH_cw_polar_observer_telegraph": "GFX_BSM_cw_hrh_anomaly",
        "HRH_cw_awakened_age_neutrality_or_league": "GFX_goal_generic_neutrality_focus",
    },
    "IND": {
        "IND_cw_bsm_root": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "IND_cw_nehru_republic_charter": "GFX_BSM_cw_ind_charter",
        "IND_cw_patel_integration_bureau": "GFX_goal_RAJ_dreams_of_ahand_hindustan",
        "IND_cw_non_aligned_asian_diplomacy": "GFX_goal_RAJ_increased_chinese_cooperation",
        "IND_cw_five_year_industrial_grid": "GFX_focus_generic_industry_2",
        "IND_cw_indian_ocean_sterling_trade": "GFX_BSM_cw_pact_mdv_ind",
        "IND_cw_trombay_atomic_program": "GFX_goal_generic_nuclear_energy",
        "IND_cw_sarabhai_space_committee": "GFX_goal_generic_double_research",
        "IND_cw_manekshaw_army_reform": "GFX_focus_RAJ_indianisation_of_army",
        "IND_cw_mountain_corps_doctrine": "GFX_focus_RAJ_indian_gurkhas",
        "IND_cw_indian_navy_expansion": "GFX_goal_generic_blue_navy",
        "IND_cw_iaf_jet_modernization": "GFX_goal_generic_air_jet_new",
        "IND_cw_himalayan_gandara_watch": "GFX_BSM_cw_ind_anomaly",
        "IND_cw_counter_xenophobe_awakening": "GFX_focus_RAJ_lions_of_the_great_war",
        "IND_cw_1956_asian_commonwealth_giant": "GFX_focus_generic_the_giant_wakes",
        "IND_cw_base_delhi_administration": "GFX_focus_RAJ_clamp_down_on_corruption",
        "IND_cw_base_railway_consolidation": "GFX_goal_generic_train",
        "IND_cw_base_ordinance_factories": "GFX_goal_ammunitions",
        "IND_cw_base_science_institutes": "GFX_goal_generic_education",
        "IND_cw_base_provincial_autonomy": "GFX_focus_RAJ_british_investors",
    },
    "ERO": {
        "ERO_cw_islands_assembly": "GFX_BSM_cw_ero_charter",
        "ERO_cw_mythological_publishing_state": "GFX_BSM_cw_ero_publishing_state",
        "ERO_cw_parliamentary_commonwealth_turn": "GFX_goal_generic_democracy",
        "ERO_cw_pacific_senate_neutrality": "GFX_goal_generic_neutrality_focus",
        "ERO_cw_two_islands_compact": "GFX_focus_generic_treaty",
        "ERO_cw_midcentury_civic_modernization": "GFX_goal_constitution",
        "ERO_cw_1956_southern_renaissance": "GFX_focus_research2",
        "ERO_cw_cook_strait_free_port": "GFX_focus_generic_shipbuilding",
        "ERO_cw_geothermal_and_dairy_boom": "GFX_goal_power_plant",
        "ERO_cw_cultural_export_houses": "GFX_goal_generic_economics_reform",
        "ERO_cw_wellington_academy_science": "GFX_goal_generic_education",
        "ERO_cw_1950s_trans_tasman_aviation_hub": "GFX_goal_generic_airport",
        "ERO_cw_island_territorial_brigades": "GFX_goal_generic_army_elite",
        "ERO_cw_tasman_escort_squadron": "GFX_BSM_cw_ero_tasman_escort",
        "ERO_cw_maritime_patrol_squadrons": "GFX_goal_generic_air_naval_bomber2_new",
        "ERO_cw_amphibious_southern_guard": "GFX_goal_generic_amphibious_assault",
        "ERO_cw_1950s_jet_maritime_shield": "GFX_goal_generic_air_jet_new",
        "ERO_cw_waystation_commonwealth_ties": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "ERO_cw_south_island_antarctic_listen": "GFX_BSM_cw_ero_anomaly",
        "ERO_cw_utopia_and_tasman_pact": "GFX_goal_generic_peaceful_diplomacy",
        "ERO_cw_awakened_southern_stance": "GFX_goal_generic_foreign_diplomacy",
    },
    "MDV": {
        "MDV_cw_male_council": "GFX_BSM_cw_mdv_charter",
        "MDV_cw_coral_myth_court": "GFX_goal_islam_and_state",
        "MDV_cw_sultanate_charter": "GFX_focus_generic_monarchy_1",
        "MDV_cw_amin_didi_republic": "GFX_goal_generic_democracy",
        "MDV_cw_education_modernization": "GFX_goal_generic_education",
        "MDV_cw_island_constitutional_act": "GFX_goal_constitution",
        "MDV_cw_indian_ocean_federal_hub": "GFX_goal_generic_double_research",
        "MDV_cw_nasir_1956_horizon": "GFX_goal_changing_times",
        "MDV_cw_copra_tuna_guild": "GFX_goal_generic_agriculture",
        "MDV_cw_male_harbor_dredging": "GFX_focus_generic_shipbuilding",
        "MDV_cw_shiga_maritime_bank": "GFX_goal_generic_banking",
        "MDV_cw_synthetic_desalination_fuel": "GFX_goal_refining",
        "MDV_cw_indian_ocean_freeport": "GFX_BSM_cw_mdv_ocean_freeport",
        "MDV_cw_addu_gan_survey": "GFX_goal_generic_airport",
        "MDV_cw_atoll_marines": "GFX_goal_generic_amphibious_assault",
        "MDV_cw_patrol_destroyer_squadron": "GFX_focus_generic_destroyer",
        "MDV_cw_flying_boat_patrol": "GFX_goal_generic_air_naval_bomber2_new",
        "MDV_cw_radar_coral_chain": "GFX_goal_fortify_city_AA",
        "MDV_cw_joint_indian_ocean_fleet": "GFX_BSM_cw_mdv_atoll_fleet",
        "MDV_cw_commonwealth_route_treaty": "GFX_goal_liberty_ships",
        "MDV_cw_ceylon_india_shuttle": "GFX_BSM_cw_pact_mdv_ind",
        "MDV_cw_chagos_gbr_defense_pact": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "MDV_cw_ancient_monolith_watch": "GFX_BSM_cw_mdv_anomaly",
    },
    "JEY": {
        "JEY_cw_states_assembly": "GFX_BSM_cw_jey_charter",
        "JEY_cw_crown_bailiwick_statute": "GFX_focus_generic_monarchy_1",
        "JEY_cw_bailiff_coutanche_reform": "GFX_goal_generic_democracy",
        "JEY_cw_norman_custom_senate": "GFX_goal_constitution",
        "JEY_cw_norman_heritage_schools": "GFX_goal_generic_education",
        "JEY_cw_states_fiscal_autonomy": "GFX_goal_generic_economics_reform",
        "JEY_cw_1948_constitutions_horizon": "GFX_focus_research2",
        "JEY_cw_jersey_royal_cattle_exports": "GFX_goal_generic_agriculture",
        "JEY_cw_st_helier_deep_berth": "GFX_focus_generic_shipbuilding",
        "JEY_cw_shiga_offshore_trust": "GFX_BSM_cw_jey_offshore_trust",
        "JEY_cw_st_aubin_power_station": "GFX_goal_power_plant",
        "JEY_cw_channel_entrepot_exchange": "GFX_goal_stock_exchange",
        "JEY_cw_royal_jersey_militia": "GFX_goal_generic_army_elite",
        "JEY_cw_granite_cliff_bunkers": "GFX_BSM_cw_jey_granite_bastion",
        "JEY_cw_st_helier_patrol_flotilla": "GFX_goal_coastal_navy",
        "JEY_cw_st_peter_aerodrome": "GFX_goal_generic_air_fighter2_new",
        "JEY_cw_channel_radar_watch": "GFX_goal_fortify_city_AA",
        "JEY_cw_channel_guardian_command": "GFX_goal_generic_city_chain_forts",
        "JEY_cw_twin_bailiwick_council": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "JEY_cw_guernsey_customs_union": "GFX_BSM_cw_pact_jey_ggy",
        "JEY_cw_london_city_clearing_link": "GFX_goal_generic_banking",
        "JEY_cw_channel_rift_watch": "GFX_BSM_cw_jey_anomaly",
    },
    "GGY": {
        "GGY_cw_royal_court_deliberation": "GFX_BSM_cw_ggy_charter",
        "GGY_cw_crown_protectorate_oath": "GFX_focus_generic_monarchy_2",
        "GGY_cw_sherwill_civic_cabinet": "GFX_goal_generic_democracy",
        "GGY_cw_sark_feudal_parish_union": "GFX_goal_constitution",
        "GGY_cw_alderney_sark_charter": "GFX_goal_generic_education",
        "GGY_cw_bailiff_reform_commission": "GFX_goal_generic_citizens",
        "GGY_cw_1956_channel_autonomous_act": "GFX_focus_research2",
        "GGY_cw_glasshouse_tomato_boom": "GFX_BSM_cw_ggy_glasshouse_port",
        "GGY_cw_st_peter_port_quarries": "GFX_focus_generic_shipbuilding",
        "GGY_cw_shiga_horticultural_fund": "GFX_goal_generic_banking",
        "GGY_cw_alderney_tidal_engineering": "GFX_goal_power_plant",
        "GGY_cw_bailiwick_free_exchange": "GFX_goal_stock_exchange",
        "GGY_cw_castle_cornet_garrison": "GFX_BSM_cw_ggy_cornet_fortress",
        "GGY_cw_casemate_coastal_ring": "GFX_focus_generic_coastal_fort",
        "GGY_cw_alderney_race_patrol": "GFX_goal_coastal_navy",
        "GGY_cw_pleinmont_airfield_chain": "GFX_goal_generic_air_naval_bomber2_new",
        "GGY_cw_channel_acoustic_radar": "GFX_goal_fortify_city_AA",
        "GGY_cw_archipelago_citadel_fleet": "GFX_goal_generic_blue_navy",
        "GGY_cw_brother_bailiwick_pact": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "GGY_cw_jersey_ferry_joint_pool": "GFX_BSM_cw_pact_jey_ggy",
        "GGY_cw_gbr_lon_fiscal_shield": "GFX_focus_generic_treaty",
        "GGY_cw_atlantic_deep_monolith_watch": "GFX_BSM_cw_ggy_anomaly",
    },
    "GIB": {
        "GIB_cw_rock_governors_council": "GFX_BSM_cw_gib_charter",
        "GIB_cw_crown_fortress_mandate": "GFX_focus_generic_monarchy_1",
        "GIB_cw_joshua_hassan_aacr": "GFX_goal_generic_democracy",
        "GIB_cw_mediterranean_free_senate": "GFX_goal_constitution",
        "GIB_cw_civic_education_union": "GFX_goal_generic_education",
        "GIB_cw_legislative_council_1950": "GFX_goal_generic_election",
        "GIB_cw_constitutional_port_hub": "GFX_goal_generic_double_research",
        "GIB_cw_1956_mediterranean_crossroad": "GFX_focus_generic_self_management",
        "GIB_cw_dockyard_drydock_guild": "GFX_focus_generic_shipbuilding",
        "GIB_cw_shiga_strait_clearing": "GFX_goal_generic_banking",
        "GIB_cw_rock_desalination_reservoirs": "GFX_goal_refining",
        "GIB_cw_north_front_jet_hub": "GFX_BSM_cw_gib_north_front_jet",
        "GIB_cw_pillars_hercules_freeport": "GFX_goal_stock_exchange",
        "GIB_cw_great_siege_tunnel_expansion": "GFX_BSM_cw_gib_rock_tunnels",
        "GIB_cw_gibraltar_regiment_modernization": "GFX_goal_generic_artillery_improved",
        "GIB_cw_force_h_flagship_bastion": "GFX_BSM_cw_gib_force_h_bastion",
        "GIB_cw_north_front_runway_squadrons": "GFX_goal_generic_air_fighter2_new",
        "GIB_cw_rock_surface_radar_array": "GFX_goal_fortify_city_AA",
        "GIB_cw_force_h_jet_modernization": "GFX_goal_generic_air_naval_bomber2_new",
        "GIB_cw_mediterranean_sentinel_fortress": "GFX_focus_generic_coastal_fort",
        "GIB_cw_gatekeeper_strait_accord": "GFX_BSM_cw_pact_gib_gbr",
        "GIB_cw_iberia_trade_bridge": "GFX_goal_liberty_ships",
        "GIB_cw_commonwealth_med_dispatch": "GFX_goal_tfv_strengthen_commonwealth_ties",
        "GIB_cw_hercules_pillars_anomaly_watch": "GFX_BSM_cw_gib_anomaly",
    },
    "IRE": {
        "IRE_cw_dail_eireann_assembly": "GFX_BSM_cw_ire_charter",
        "IRE_cw_1937_constitution_act": "GFX_goal_IRE_fianna_fail",
        "IRE_cw_republic_of_ireland_1948": "GFX_goal_IRE_our_way",
        "IRE_cw_neutral_nonaligned_coalition": "GFX_goal_IRE_the_celtic_way",
        "IRE_cw_gaelic_academic_revival": "GFX_goal_generic_education",
        "IRE_cw_administrative_reorganization": "GFX_goal_IRE_offense_against_the_state_act",
        "IRE_cw_emerald_research_institute": "GFX_goal_generic_double_research",
        "IRE_cw_1956_republican_maturity": "GFX_goal_generic_democracy",
        "IRE_cw_shannon_hydro_electrification": "GFX_goal_power_plant",
        "IRE_cw_cork_limerick_shipyards": "GFX_focus_generic_shipbuilding",
        "IRE_cw_shiga_diaspora_remittances": "GFX_goal_generic_banking",
        "IRE_cw_shannon_transatlantic_free_zone": "GFX_BSM_cw_ire_shannon_hub",
        "IRE_cw_industrial_development_authority": "GFX_focus_generic_industry_2",
        "IRE_cw_irish_defence_forces_reform": "GFX_goal_IRE_island_defences",
        "IRE_cw_curragh_mobile_brigades": "GFX_goal_IRE_tank",
        "IRE_cw_irish_naval_service_corvettes": "GFX_focus_generic_destroyer",
        "IRE_cw_baldonnel_air_corps": "GFX_goal_generic_air_fighter2_new",
        "IRE_cw_shannon_radar_skywatch": "GFX_goal_fortify_city_AA",
        "IRE_cw_arctic_atlantic_maritime_patrol": "GFX_goal_generic_air_naval_bomber2_new",
        "IRE_cw_emerald_sovereign_shield": "GFX_BSM_cw_ire_sovereign_shield",
        "IRE_cw_london_dublin_reconciliation": "GFX_BSM_cw_pact_ire_lon",
        "IRE_cw_northern_ireland_119_dialogue": "GFX_goal_IRE_united_ireland",
        "IRE_cw_nonaligned_atlantic_league": "GFX_goal_generic_foreign_diplomacy",
        "IRE_cw_celtic_sea_anomaly_watch": "GFX_BSM_cw_ire_anomaly",
    },
    "POS": {
        "POS_cw_north_sea_platform_charter": "GFX_BSM_cw_pos_charter",
        "POS_cw_offshore_pirate_broadcasts": "GFX_BSM_cw_pos_pirate_radio",
        "POS_cw_thames_estuary_clearing": "GFX_BSM_cw_pos_estuary_clearing",
        "POS_cw_rough_tower_radar_array": "GFX_focus_generic_coastal_fort",
        "POS_cw_london_gbr_recognition_pact": "GFX_BSM_cw_pact_pos_gbr",
        "POS_cw_1956_north_sea_monolith_watch": "GFX_BSM_cw_pos_anomaly",
    },
}


def load_sprites():
    sprites = {}
    shines = set()
    bsm_goals = set()
    for p in sorted((MOD / "interface").rglob("*.gfx")):
        txt = p.read_text(encoding="utf-8-sig", errors="ignore")
        is_bsm = (p.name == "BSM_goals.gfx")
        for block in re.finditer(r"spriteType\s*=\s*\{([^}]*)\}", txt, re.I | re.S):
            body = block.group(1)
            nm = re.search(r'name\s*=\s*"([^"]+)"', body, re.I)
            tx = re.search(r'texturefile\s*=\s*"([^"]+)"', body, re.I)
            if nm:
                name = nm.group(1)
                tex = tx.group(1).replace("\\", "/") if tx else ""
                if name.endswith("_shine"):
                    shines.add(name[:-6])
                elif tex and (MOD / tex).is_file():
                    sprites[name] = (tex, str(p.relative_to(MOD)))
                    if is_bsm:
                        bsm_goals.add(name)
    return sprites, shines, bsm_goals


def main() -> int:
    sprites, shines, bsm_goals = load_sprites()
    errors = []

    # Validate assignments before writing anything
    all_bsm_cw = {nm for nm in sprites if nm.startswith("GFX_BSM_cw_")}
    used_bsm_cw = set()

    for tag, fn, pref in FILE_CONFIGS:
        # Check intra-nation uniqueness
        per_nation_icons = []
        # For IND merged check later too
        for fid, icon in ASSIGNMENTS[tag].items():
            # When validating a partial file pair (IND has two files under same tag)
            if icon not in sprites:
                errors.append(f"{tag}/{fid}: sprite '{icon}' missing or texture missing on disk")
                continue
            if icon not in shines and icon not in bsm_goals:
                errors.append(f"{tag}/{fid}: sprite '{icon}' has no _shine definition")
            if icon.startswith("GFX_BSM_cw_"):
                used_bsm_cw.add(icon)

        # Uniqueness check per nation
        seen_cnt = Counter(ASSIGNMENTS[tag].values())
        dupes = {k: v for k, v in seen_cnt.items() if v > 1}
        if dupes:
            errors.append(f"{tag}: duplicate icons within nation assignment map: {dupes}")

    missing_custom = sorted(all_bsm_cw - used_bsm_cw)
    if missing_custom:
        errors.append(f"Unused custom GFX_BSM_cw_* icons: {missing_custom}")

    if errors:
        for e in errors:
            print("ERROR:", e)
        return 1

    # Patch each focus file surgically, updating ONLY icon = ... inside matched target focuses
    total_updated = 0
    for tag, fn, pref in FILE_CONFIGS:
        fp = MOD / "common/national_focus" / fn
        lines = fp.read_text(encoding="utf-8-sig").splitlines(keepends=True)
        out_lines = []
        current_fid = None
        brace_depth = 0
        focus_depth = None
        updated_here = []
        seen_target_ids = set()

        for line in lines:
            code = line.split("#", 1)[0]
            opens = code.count("{")
            closes = code.count("}")

            if focus_depth is None and re.match(r"^\s*(?:shared_)?focus\s*=\s*\{", code):
                focus_depth = brace_depth + opens - closes
                current_fid = None
            elif focus_depth is not None:
                m_id = re.match(r"^\s*id\s*=\s*([^\s#{}]+)", code)
                if m_id and brace_depth == focus_depth:
                    current_fid = m_id.group(1)
                m_ic = re.match(r"^(\s*icon\s*=\s*)([^\s#{}]+)(.*)$", line.rstrip("\r\n"))
                if m_ic and current_fid and (pref is None or current_fid.startswith(pref)):
                    if current_fid not in ASSIGNMENTS[tag]:
                        print(f"ERROR: unmapped focus id '{current_fid}' in {fn}")
                        return 1
                    new_icon = ASSIGNMENTS[tag][current_fid]
                    eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
                    line = f"{m_ic.group(1)}{new_icon}{m_ic.group(3)}{eol}"
                    updated_here.append(current_fid)
                    seen_target_ids.add(current_fid)

            brace_depth += opens - closes
            if focus_depth is not None and brace_depth < focus_depth:
                focus_depth = None
                current_fid = None
            out_lines.append(line)

        fp.write_text("".join(out_lines), encoding="utf-8")
        total_updated += len(updated_here)
        print(f"Updated {len(updated_here):2d} icons in {fn}")

    print(f"Total focuses updated: {total_updated}, all {len(all_bsm_cw)} custom GFX_BSM_cw_* icons consumed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
