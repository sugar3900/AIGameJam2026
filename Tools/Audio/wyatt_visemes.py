"""Shared Wyatt lip shapes for Blender and the game bake."""
CHANNELS = ("jawOpen", "mouthWide", "mouthFunnel", "mouthPucker", "mouthPress", "mouthF")
# ARPABET groups. Values are offsets from a relaxed, closed mouth.
SHAPES = {
    "SIL": (0,),
    "M B P": (0, 0, 0, 0, .74),
    "F V": (.09, .12, 0, 0, 0, .94),
    "AA AE AY AW": (.63, .32),
    "AH EH EY": (.44, .28),
    "IH IY Y": (.26, .61),
    "OW AO OY": (.44, 0, .72, .28),
    "UW UH W": (.20, 0, .46, .73),
    "R ER SH CH JH ZH": (.17, 0, .33, .19),
    "S Z T D N": (.10, .26),
    "K G L TH DH NG HH": (.22, .13),
}
MOUTH = {name: dict(zip(CHANNELS, values)) for group, values in SHAPES.items()
         for name in group.split()}


def speech(phones, time):
    # Smooth adjacent phones over about two frames, anticipating the sound slightly.
    result = {}
    for offset, weight in [(-.04, .2), (0, .6), (.04, .2)]:
        t = time + .035 + offset
        name = next((p["phone"] for p in phones if p["start"] <= t < p["end"]), "SIL")
        for channel, value in MOUTH[name].items():
            result[channel] = result.get(channel, 0) + value * weight
    return result
