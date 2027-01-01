// SceneManager.environmentType: what the ground of each room is made of, for the dust the Knight raises and his footsteps
// (0 dust, 1 grass, 2 bone, 3 spa, 4 metal, 5 nothing, 6 water). Rooms not listed are 0. EnviroRegion changes it in places.
static const struct { int type; const char *rooms; } ENVIRO[] = {
    { 1, " Deepnest_43 Fungus1_01 Fungus1_01b Fungus1_02 Fungus1_03 Fungus1_04 Fungus1_05 Fungus1_06 Fungus1_07 Fungus1_08 Fungus1_09 Fungus1_10 Fungus1_11 "
         "Fungus1_12 Fungus1_13 Fungus1_14 Fungus1_15 Fungus1_17 Fungus1_19 Fungus1_21 Fungus1_22 Fungus1_23 Fungus1_24 Fungus1_25 Fungus1_26 Fungus1_29 "
         "Fungus1_30 Fungus1_31 Fungus1_32 Fungus1_34 Fungus1_37 Fungus3_01 Fungus3_02 Fungus3_23 Fungus3_25 Fungus3_39 Fungus3_40 Fungus3_44 Fungus3_47 "
         "Fungus3_48 Fungus3_49 GG_Mega_Moss_Charger GG_Traitor_Lord Room_Fungus_Shaman " },
    { 2, " Abyss_15 Crossroads_ShamanTemple " },
    { 4, " Abyss_Lighthouse_room Room_Tram Room_Tram_RG " },
    { 6, " Crossroads_30 Fungus1_Slug GG_Dung_Defender GG_Flukemarm GG_Pipeway GG_Waterways Room_GG_Shortcut Ruins1_06 Ruins1_18 Ruins1_27 Ruins2_04 Ruins2_06 "
         "Ruins2_08 Waterways_01 Waterways_02 Waterways_03 Waterways_04 Waterways_04b Waterways_05 Waterways_06 Waterways_07 Waterways_08 Waterways_09 "
         "Waterways_12 Waterways_13 Waterways_14 Waterways_15 " },
};
