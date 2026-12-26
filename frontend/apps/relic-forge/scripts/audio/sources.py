"""Where the recorded sounds that are not instruments come from. All of them are in the public domain (CC0 or US Government work)."""
import urllib.parse
RAW = 'https://raw.githubusercontent.com/'
RPG, CASINO = [RAW + 'zuujis-cc0/opengameart-kenney-sound-effect/HEAD/' + p for p in ('50-rpg-sound-effects/RPGsounds_Kenney/OGG/', '54-casino-sound-effects-cards-dice-chips/kenney_casino-audio/Audio/')]  # Kenney, CC0
IMPACT = RAW + 'Boyquotes/kenney-impact-sounds-for-godot/HEAD/addons/kenney impact sounds/'  # Kenney, CC0
BENB = RAW + 'Robj1925/free-sfx-library/HEAD/sounds/lavender-cc0-sounds/'  # Ben Burnes, CC0
PARKS = 'https://www.nps.gov/nps-audiovideo/legacy/mp3/'  # US National Park Service

TAKES = {
    **{f'wood{i + 1}': f'{IMPACT}impact_wood_light_00{i}.ogg' for i in range(5)}, **{f'plank{i + 1}': f'{IMPACT}impact_plank_medium_00{i}.ogg' for i in range(5)}, 'soft1': f'{IMPACT}impact_soft_heavy_000.ogg',
    'coins1': RPG + 'handleCoins.ogg', 'coins2': RPG + 'handleCoins2.ogg', 'page2': RPG + 'bookFlip2.ogg', 'page3': RPG + 'bookFlip3.ogg', 'bookclose': RPG + 'bookClose.ogg', 'lid': RPG + 'bookPlace3.ogg',
    'cloth1': RPG + 'cloth1.ogg', 'ribbon': RPG + 'clothBelt2.ogg', 'creak2': RPG + 'creak2.ogg', 'creak3': RPG + 'creak3.ogg', 'chain': RPG + 'metalPot2.ogg',
    'stack5': CASINO + 'chips-stack-5.ogg', 'counter2': CASINO + 'chip-lay-2.ogg',
    'thunk': BENB + 'bb - Toolbox Rummaging (Sept 2021)/Good Thunk.wav', 'ratchet': BENB + 'bb - Smol Mechanisms (May 2021)/Ratchet Muted 3.wav',
    'whoosh1': BENB + 'Micro Pack - Organic Wooshes/Twirl Smol 1.wav', 'leaves2': BENB + 'bb - Books Paper Writing (Jan 2021)/Page Turn 2.wav',
    'leaves': PARKS + 'imr/avElement/yell-040201LowerGeyserBasinWindInTreesBinaural01011.mp3',
}
NATURE = {
    'wind': PARKS + 'imr/avElement/yell-YELLCabinSoundsWind20160912T032.mp3', 'owl': PARKS + 'nri/avElement/nri-SpottedOwlYOSE.mp3',
    'thrush1': PARKS + 'imr/avElement/romo-HETHROMO5252016GemLakeTrail.mp3', 'thrush3': PARKS + 'imr/avElement/romo-HETHROMO672017BierstadtLake.mp3',
}
