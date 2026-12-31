from __future__ import annotations

from math import isfinite


GASES_AT_ROOM_TEMP = {"H", "N", "O", "F", "Cl", "He", "Ne", "Ar", "Kr", "Xe", "Rn", "Og"}
LIQUIDS_AT_ROOM_TEMP = {"Br", "Hg"}
SYNTHETIC_ELEMENTS = {
    "Tc",
    "Pm",
    "Np",
    "Pu",
    "Am",
    "Cm",
    "Bk",
    "Cf",
    "Es",
    "Fm",
    "Md",
    "No",
    "Lr",
    "Rf",
    "Db",
    "Sg",
    "Bh",
    "Hs",
    "Mt",
    "Ds",
    "Rg",
    "Cn",
    "Nh",
    "Fl",
    "Mc",
    "Lv",
    "Ts",
    "Og",
}
RADIOACTIVE_ELEMENTS = {
    "Tc",
    "Pm",
    "Po",
    "At",
    "Rn",
    "Fr",
    "Ra",
    "Ac",
    "Th",
    "Pa",
    "U",
    "Np",
    "Pu",
    "Am",
    "Cm",
    "Bk",
    "Cf",
    "Es",
    "Fm",
    "Md",
    "No",
    "Lr",
    "Rf",
    "Db",
    "Sg",
    "Bh",
    "Hs",
    "Mt",
    "Ds",
    "Rg",
    "Cn",
    "Nh",
    "Fl",
    "Mc",
    "Lv",
    "Ts",
    "Og",
}

HIGH_TOXICITY_ELEMENTS = {
    "Be",
    "Cr",
    "Mn",
    "Co",
    "Ni",
    "As",
    "Se",
    "Cd",
    "Sb",
    "Te",
    "Hg",
    "Tl",
    "Pb",
    "Bi",
    "Po",
    "Ra",
    "Th",
    "U",
    "Np",
    "Pu",
    "Am",
    "Cm",
}
VIOLENT_REACTION_OR_FIRE_ELEMENTS = {
    "H",
    "Li",
    "Na",
    "K",
    "Rb",
    "Cs",
    "Fr",
    "Mg",
    "Ca",
    "Sr",
    "Ba",
    "F",
    "Cl",
    "O",
}
CORROSIVE_ELEMENTS = {"F", "Cl", "Br", "I"}


CATEGORY_PROFILES = {
    "Alkali metal": {
        "character": "Very reactive, soft, electropositive metal; usually forms +1 ions.",
        "reactivity": "Reacts strongly with water and oxygen; store away from moisture and oxidizers.",
        "bonding": "Mostly ionic compounds; powerful reducing agent in elemental form.",
        "uses": "Salts, batteries, heat-transfer media, specialty reagents, and teaching demonstrations.",
        "safety": "Elemental alkali metals can ignite or explode with water; handle only with proper lab controls.",
    },
    "Alkaline earth": {
        "character": "Reactive metal; commonly forms +2 ions and basic oxides/hydroxides.",
        "reactivity": "Reactivity increases down the group; reacts with acids and, for heavier members, water.",
        "bonding": "Mainly ionic salts and oxides; many compounds are hard, refractory, or sparingly soluble.",
        "uses": "Alloys, construction materials, flares, medicines, pigments, and laboratory reagents.",
        "safety": "Dusts and soluble salts may irritate or be toxic depending on the element and compound.",
    },
    "Transition metal": {
        "character": "Dense metal with variable oxidation states and colored coordination compounds.",
        "reactivity": "Moderate to low as pure metals; many ions catalyze redox reactions.",
        "bonding": "Metallic bonding in the element; ionic/covalent and coordination bonding in compounds.",
        "uses": "Structural alloys, catalysts, electronics, pigments, plating, and analytical chemistry.",
        "safety": "Toxicity depends strongly on the ion and compound; avoid inhaling dusts or soluble salts.",
    },
    "Post-transition metal": {
        "character": "Relatively soft metal with lower melting point and more covalent compound character.",
        "reactivity": "Often less reactive than alkali/alkaline earth metals but reacts with acids or oxidizers.",
        "bonding": "Metallic as element; ionic-covalent behavior in salts and oxides.",
        "uses": "Electronics, alloys, solders, coatings, shielding, and specialty materials.",
        "safety": "Some members are highly toxic; compound-specific SDS guidance matters.",
    },
    "Metalloid": {
        "character": "Intermediate metal/nonmetal behavior; often semiconducting or network-covalent.",
        "reactivity": "Usually moderate; chemistry depends on oxidation state and oxide formation.",
        "bonding": "Covalent networks, semiconductors, and mixed ionic-covalent compounds.",
        "uses": "Semiconductors, glass, ceramics, flame retardants, dopants, and specialty alloys.",
        "safety": "Several metalloid compounds are toxic; avoid dusts and soluble compounds.",
    },
    "Nonmetal": {
        "character": "Nonmetallic element; tends to form covalent molecules or anions.",
        "reactivity": "Ranges from relatively stable network solids to highly reactive molecular species.",
        "bonding": "Covalent bonding is common; ionic salts form with metals.",
        "uses": "Biochemistry, polymers, fertilizers, fuels, acids, oxidants, and industrial gases.",
        "safety": "Hazards vary widely: some are essential nutrients, while some compounds are poisonous or corrosive.",
    },
    "Halogen": {
        "character": "Highly reactive nonmetal; commonly forms -1 halide ions.",
        "reactivity": "Strong oxidizing behavior, especially for lighter halogens.",
        "bonding": "Diatomic molecules as elements; ionic halides with metals and covalent organohalides.",
        "uses": "Disinfection, pharmaceuticals, polymers, etching, lamps, and analytical reagents.",
        "safety": "Elemental halogens are corrosive/toxic oxidizers; many compounds require ventilation and PPE.",
    },
    "Noble gas": {
        "character": "Very low chemical reactivity because the valence shell is filled.",
        "reactivity": "Generally inert; heavier noble gases can form rare compounds under special conditions.",
        "bonding": "Monatomic gas in normal conditions; limited compound chemistry for heavier members.",
        "uses": "Lighting, shielding atmospheres, lasers, cryogenics, diving mixtures, and research.",
        "safety": "Mostly asphyxiation risk in confined spaces; radioactive members also present radiation hazards.",
    },
    "Lanthanide": {
        "character": "Rare-earth metal; usually forms +3 ions with magnetic and optical behavior.",
        "reactivity": "Oxidizes in air and reacts with acids; chemistry is dominated by hard Lewis-acid ions.",
        "bonding": "Metallic element; ionic salts and coordination compounds are common.",
        "uses": "Magnets, phosphors, lasers, catalysts, glass additives, batteries, and electronics.",
        "safety": "Dusts can burn; soluble salts may irritate and should be handled as lab chemicals.",
    },
    "Actinide": {
        "character": "Heavy f-block metal; many members are radioactive with variable oxidation states.",
        "reactivity": "Air-sensitive or oxide-forming metals; redox chemistry can be complex.",
        "bonding": "Metallic, ionic, and coordination bonding; 5f electrons contribute to unusual chemistry.",
        "uses": "Nuclear fuel, research, radiography, smoke detectors, power sources, and specialist materials.",
        "safety": "Radiological and chemical toxicity can be severe; specialist controls are required.",
    },
}


SPECIFIC_NOTES = {
    "H": {
        "uses": "Fuel cells, ammonia synthesis, hydrogenation, rockets, metallurgy, and pH chemistry.",
        "safety": "Extremely flammable gas; forms explosive mixtures with air.",
    },
    "C": {
        "uses": "Organic chemistry, graphite, diamond, carbon fiber, electrodes, fuels, and nanomaterials.",
        "safety": "Elemental carbon is often low hazard, but carbon monoxide and cyanide compounds are highly toxic.",
        "compounds": "CO2, CO, CH4, carbonates, carbides, organic compounds, and cyanide ion CN-.",
    },
    "N": {
        "uses": "Inert atmospheres, fertilizers, explosives, proteins, pharmaceuticals, and cryogenic liquid nitrogen.",
        "safety": "Nitrogen gas can displace oxygen; many nitrogen compounds, including cyanides/nitriles, need careful hazard review.",
        "compounds": "N2, NH3, nitrates, nitrites, amines, amides, and cyanide ion CN-.",
    },
    "O": {
        "uses": "Respiration, steelmaking, water treatment, medical oxygen, oxidizers, and combustion.",
        "safety": "Oxygen-enriched atmospheres greatly increase fire risk.",
    },
    "F": {"safety": "Fluorine is an extremely reactive, toxic, corrosive oxidizing gas."},
    "Cl": {"safety": "Chlorine is a toxic, corrosive gas and strong respiratory irritant."},
    "Br": {"safety": "Bromine is a volatile, corrosive, toxic liquid."},
    "Hg": {"safety": "Mercury vapor and many mercury compounds are highly toxic and bioaccumulative."},
    "Pb": {"safety": "Lead and lead compounds are cumulative poisons, especially harmful to the nervous system."},
    "As": {"safety": "Arsenic and many arsenic compounds are highly toxic and carcinogenic."},
    "Cd": {"safety": "Cadmium compounds are highly toxic and carcinogenic; kidney damage is a major concern."},
    "Be": {"safety": "Beryllium dust and compounds can cause serious chronic lung disease."},
    "U": {"safety": "Uranium is chemically toxic and radioactive; controls depend on isotope and form."},
    "Pu": {"safety": "Plutonium is highly radiotoxic; specialist nuclear controls are mandatory."},
    "Ra": {"safety": "Radium is intensely radioactive and biologically hazardous."},
    "Rn": {"safety": "Radon is a radioactive gas and significant inhalation hazard in enclosed spaces."},
}


CYANIDE_NOTE = [
    "Cyanide reference (CN-) | السيانيد",
    "Cyanide is not a periodic-table element. It is a polyatomic ion made from carbon and nitrogen.",
    "Formula: CN- | Key atoms: C and N | Typical salts/acids: NaCN, KCN, HCN.",
    "Hazard: highly toxic; can block cellular respiration. Treat cyanide compounds as emergency-level poisons.",
    "Do not mix cyanides with acids because hydrogen cyanide gas can be released.",
    "Use the periodic table entries for Carbon (C) and Nitrogen (N) to study the elements that build cyanide.",
]


def is_cyanide_query(query: str) -> bool:
    normalized = query.strip().lower().replace("ـ", "")
    return normalized in {"cyanide", "cyanid", "cn", "cn-", "سيانيد", "السيانيد"}


def cyanide_detail_lines() -> list[str]:
    return CYANIDE_NOTE[:]


def _standard_state(symbol: str) -> str:
    if symbol in GASES_AT_ROOM_TEMP:
        return "Gas at room temperature"
    if symbol in LIQUIDS_AT_ROOM_TEMP:
        return "Liquid at room temperature"
    if symbol in SYNTHETIC_ELEMENTS and symbol not in {"Tc", "Pm"}:
        return "Synthetic radioactive solid; bulk properties are partly predicted"
    return "Solid at room temperature"


def _metallic_character(category: str) -> str:
    if category in {"Alkali metal", "Alkaline earth", "Transition metal", "Post-transition metal", "Lanthanide", "Actinide"}:
        return "Metal"
    if category == "Metalloid":
        return "Metalloid / semiconductor-like"
    return "Nonmetal"


def _valence_hint(details: dict) -> str:
    group = details.get("group")
    category = details.get("category", "")
    if category == "Noble gas":
        return "Filled valence shell; usually 8 valence electrons except helium with 2."
    if category in {"Transition metal", "Lanthanide", "Actinide"}:
        return "Variable valence because d/f electrons can participate in bonding."
    if isinstance(group, int):
        if group <= 2:
            return f"About {group} main valence electron(s)."
        if 13 <= group <= 18:
            return f"About {group - 10} main valence electron(s)."
    return "Valence depends on oxidation state and compound environment."


def _estimated_neutrons(details: dict) -> str:
    mass = details.get("atomic_mass")
    number = details.get("number")
    if isinstance(mass, (int, float)) and isinstance(number, int) and isfinite(float(mass)):
        return str(max(round(float(mass)) - number, 0))
    return "n/a"


def _natural_origin(symbol: str) -> str:
    if symbol in SYNTHETIC_ELEMENTS:
        return "Synthetic or mostly synthetic; no stable natural abundance for ordinary samples."
    if symbol in RADIOACTIVE_ELEMENTS:
        return "Naturally radioactive; abundance depends on isotope and decay chain."
    return "Occurs naturally; abundance depends on minerals, atmosphere, oceans, or biology."


def _radioactivity_text(symbol: str) -> str:
    if symbol in RADIOACTIVE_ELEMENTS:
        return "Radioactive; isotope half-life and radiation type are essential safety data."
    return "No naturally radioactive isotope dominates ordinary stable samples."


def _toxicity_rating(symbol: str, category: str) -> str:
    if symbol in HIGH_TOXICITY_ELEMENTS:
        return "Yes - high concern for the element and/or many common compounds."
    if symbol in RADIOACTIVE_ELEMENTS:
        return "Yes - radioactive elements also require radiological toxicity controls."
    if category in {"Noble gas", "Alkali metal", "Alkaline earth"}:
        return "Depends on compound and exposure route; not all elemental forms are highly toxic."
    return "Depends on compound; check the exact material before handling."


def _explosive_hazard(symbol: str, category: str) -> str:
    if symbol in {"Li", "Na", "K", "Rb", "Cs", "Fr"}:
        return "Reactive hazard - can ignite or react violently with water; explosion risk in poor handling."
    if symbol == "H":
        return "Flammable/explosive - hydrogen-air mixtures can explode."
    if symbol in {"F", "Cl", "O"}:
        return "Oxidizer/reactive hazard - can intensify fire or react violently with fuels/reducers."
    if category in {"Lanthanide", "Actinide"}:
        return "Dust/fire hazard for some forms; not normally classed as an explosive element."
    return "No typical explosive hazard for the pure element under normal conditions."


def _corrosive_hazard(symbol: str, category: str) -> str:
    if symbol in CORROSIVE_ELEMENTS:
        return "Yes - elemental halogens are corrosive irritants."
    if category in {"Alkali metal", "Alkaline earth"}:
        return "Reactive/corrosive products can form with water or air."
    return "Depends on compound; many salts/oxides/acids can be corrosive even if the element is not."


def _common_compounds(details: dict) -> str:
    symbol = details.get("symbol", "")
    specific = SPECIFIC_NOTES.get(symbol, {})
    if "compounds" in specific:
        return specific["compounds"]
    category = details.get("category", "")
    oxidation = details.get("oxidation", "common oxidation states")
    if category == "Noble gas":
        return "Usually elemental monatomic gas; rare compounds for heavier noble gases."
    if category == "Halogen":
        return "Metal halides, hydrogen halides, interhalogens, oxoacids, and organohalides."
    if category in {"Alkali metal", "Alkaline earth"}:
        return f"Oxides, hydroxides, halides, carbonates, sulfates, and salts in oxidation state {oxidation}."
    if category == "Transition metal":
        return "Oxides, sulfides, halides, coordination complexes, alloys, and organometallics."
    if category in {"Lanthanide", "Actinide"}:
        return "Oxides, halides, nitrates, phosphates, coordination complexes, and alloys."
    if category == "Nonmetal":
        return "Hydrides, oxides, oxyanions, acids, covalent molecules, and salts with metals."
    if category == "Metalloid":
        return "Oxides, hydrides, halides, borides/silicides, and semiconductor materials."
    return "Oxides, halides, salts, alloys, and coordination compounds depending on oxidation state."


def extended_periodic_detail_lines(details: dict) -> list[str]:
    """Render sourced identity/weight data without heuristic hazard claims."""
    symbol = details.get("symbol", "Unknown")
    category = details.get("category", "Unverified legacy category")
    mass_label = details.get("atomic_weight_label", "not available")
    mass_kind = details.get("atomic_weight_kind")
    mass_range = details.get("atomic_weight_range")

    if mass_kind == "representative_mass_number":
        weight_basis = (
            "No standard atomic weight is assigned by CIAAW. "
            "The parenthesized value is the NIST 2024 mass number of the longest-lived isotope; "
            "it is not an isotope-specific atomic mass."
        )
    elif mass_kind == "abridged_standard":
        weight_basis = "CIAAW 2024 abridged standard atomic weight and stated uncertainty."
        if mass_range is not None:
            weight_basis += (
                f" CIAAW normal-material range: [{mass_range[0]:.8g}, {mass_range[1]:.8g}]."
            )
    else:
        weight_basis = "Atomic-weight basis is unavailable."

    return [
        f"{symbol} — {details.get('name', 'Unknown element')}",
        "",
        "Verified identity and mass data",
        f"Atomic number: {details.get('number', 'n/a')}",
        f"Atomic weight / representative mass number: {mass_label}",
        f"Mass basis: {weight_basis}",
        f"Period: {details.get('period', 'n/a')}",
        f"Group: {details.get('group', 'n/a')}",
        f"Legacy category label: {category}",
        "",
        "Data provenance",
        f"Atomic-weight source: {details.get('atomic_mass_source_url', 'not available')}",
        "Atomic weights use the CIAAW 2024 abridged table. Elements without a standard value use the NIST June 2024 representative mass number.",
        "Electron configuration, oxidation states, electronegativity, hazard flags, and use notes from the recovered data are omitted here because their source and verification could not be established.",
        "This periodic-table view is educational reference data, not a safety assessment. Consult the exact substance's current SDS and local procedures.",
    ]
