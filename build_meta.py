"""Builds meta.json (filter data per avatar). Run it again when Showdown adds avatars:
    python build_meta.py
Reads only Showdown and cache/, writes only meta.json and missing images to cache/. Lists are never touched."""
import colorsys
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageFilter

import server

CLIENT = "https://play.pokemonshowdown.com/js/battledata.js"
SOURCE = "https://raw.githubusercontent.com/smogon/pokemon-showdown/master/server/chat-commands/avatars.tsx"

# Gender: girls and unspecified/group are listed, everything else is a boy. Variants (-gen3 etc.) inherit from the base name.
GIRLS = set("""
acerola agatha akari amarys anabel anthea arezu ariana aromalady battlegirl bea beauty bertha bianca briar
brigette bryony burnet caitlin calaba candela candice carmine channeler charm cheryl clair cogita concordia
courtney cowgirl crushgirl cyllene cynthia dahlia daisy dawn dendra diantha drasna elaine elesa emma erika
essentia evelyn fairytalegirl fantina flannery furisodegirl gardenia geeta glacia gloria grace greta heroine
heroine2 hexmaniac hilda idol iono irida iris janine jasmine johanna juliana juniper jupiter kahili karen katy
kimonogirl klara korrina kris kunoichi kunoichi2 lacey lady lana lanette lass leaf lenora liko lillie lisia liza
lorelei lucy lusamine lyra mable madame mai maid mallow malva marley marnie mars may maylene medium mela melony
miku mina mira misty mom nancy nemona nessa nita nurse nurseryaide oichi oleana olivia olympia opal palina
parasollady penny peonia perrin phoebe picnicker plumeria pokemoncenterlady poppy punkgirl raifort rika rosa
roxanne roxie ryme sabi sabrina sada sanqua schoolgirl selene serena shauna shauntal shelly sierra sina skyla
soliera sonia tulip tyme valerie viola waitress whitney wicke winona yancy yellow zinnia zisu zossie green
canari jacinthe taunie morgan dana fennel grace johanna miriam nancy palina
""".split())
MIXED = set("""
acetrainercouple aetherfoundation2 bellelba bellepa blanche doubleteam hooligans interviewers jessiejames
oldcouple preschoolers sisandbro srandjr tateandliza teammates teamrocket twins youngcouple unknown rocket
teamaquabeta triathletebiker triathleterunner triathleteswimmer ultraforestkartenvoy sbcmember owner mirror
aarune ansha anthe anvin becca bellis caraliss clover colza dagero erbie gwynn harmony hayley heath
hyde iscan ivor jamie lebanne li lida naveen neroli phil rhi rita river rye taohua tarragon tina tricia
trinnia trista tuli vessa vince willem zirco gurkinn ginter alec amelia clive 
""".split())

# Trainer classes (everything else is a named character)
CLASSES = set("""
acetrainer acetrainercouple acetrainerf acetrainersnow acetrainersnowf aetheremployee aetheremployeef
aetherfoundation aetherfoundation2 aetherfoundationf aquagrunt aquagruntf aquasuit aromalady artist artistf backers
backersf backpacker backpackerf baker battlegirl beauty bellhop biker birdkeeper blackbelt boarder bodybuilder
bodybuilderf bugcatcher bugmaniac burglar butler cabbie cafemaster cameraman camper caretaker channeler chef clerk
clerkf clown collector cook courier cowgirl crushgirl crushkin cueball cyclist cyclistf dancer delinquent
delinquentf delinquentf2 depotagent diamondclanmember doctor doctorf doubleteam dragontamer engineer expert expertf
fairytalegirl firebreather firefighter fisher fisherman flaregrunt flaregruntf freediver furisodegirl galacticgrunt
galacticgruntf gambler gamer garcon gardener gentleman golfer guitarist harlequin hexmaniac hiker hooligans hoopster
idol infielder interviewers janitor jogger jrtrainer jrtrainerf juggler kimonogirl kindler lady lass leaguestaff
leaguestafff linebacker madame magmagrunt magmagruntf magmasuit maid medium model musician ninjaboy nurse
nurseryaide officer officeworker officeworkerf ogreclan oldcouple owner painter parasollady pearlclanmember
picnicker pilot plasmagrunt plasmagruntf player playerf pokefan pokefanf pokekid pokekidf pokemaniac pokemonbreeder
pokemonbreederf pokemoncenterlady pokemonranger pokemonrangerf policeman postman preschooler preschoolerf
preschoolers psychic psychicf psychicfjp punkgirl punkguy railstaff rainbowrocketgrunt rainbowrocketgruntf rancher
reporter richboy risingstar risingstarf rocker rocket rocketexecutive rocketexecutivef rocketgrunt rocketgruntf
rollerskater rollerskaterf roughneck ruffian ruinmaniac sage sailor sbcmember schoolboy schoolgirl schoolkid
schoolkidf scientist scientistf scubadiver securitycorps securitycorpsf sightseer sightseerf sisandbro skier skierf
skullgrunt skullgruntf skytrainer skytrainerf smasher srandjr stargrunt stargruntf streetthug striker supernerd
surfer swimmer swimmerf swimmerf2 swimmerfjp swimmerm tamer teacher teamaquabeta teamaquagruntf teamaquagruntm
teammagmagruntf teammagmagruntm teammates teamrocketgruntf teamrocketgruntm tourist touristf touristf2 trialguide
trialguidef triathletebiker triathletebikerf triathletebikerm triathleterunner triathleterunnerf triathleterunnerm
triathleteswimmer triathleteswimmerf triathleteswimmerm tuber tuberf twins unknown unknownf veteran veteranf waiter
waitress worker worker2 workerf workerice yellgrunt yellgruntf youngathlete youngathletef youngcouple youngster
""".split())

# Generation of the look (game the character/sprite comes from) for names without a -genN suffix or menu number
BASE_GEN = {}
for gen, names in {
    "1": "bill oak daisy green yellow jessiejames teamrocket",
    "2": "elm kris kurt",
    "3": """aquagrunt aquagruntf magmagrunt magmagruntf birch brandon brendan courtney glacia may mrbriney mrstone
            shelly sidney tabitha wally scott noland lucy greta spenser anabel tucker lanette celio phoebe matt""",
    "4": "rowan brigette darach argenta mira charon johanna",
    "5": "anthea concordia cedricjuniper juniper curtis yancy hugh rood zinzolin fennel nancy bugcatcher",
    "6": """az bryony calem clemont dexio diantha drasna evelyn flaregrunt flaregruntf korrina lysandre malva olympia
            ramos serena shauna siebold sina sycamore tierno trevor valerie viola wikstrom wulfric xerosic mable emma
            essentia aquasuit magmasuit lisia zinnia butler cabbie cafemaster fairytalegirl garcon gardener golfer
            punkgirl punkguy rollerskater rollerskaterf skytrainer skytrainerf tourist touristf touristf2 surfer
            scubadiver schoolboy schoolgirl chef firefighter furisodegirl grace grant nita evelyn dana morgan""",
    "7": """acerola aetheremployee aetheremployeef aetherfoundation aetherfoundation2 aetherfoundationf baoba burnet
            dulse elio faba gladion guzma hala hapu hau ilima kahili kiawe kukui lana lillie lusamine mallow mina
            molayne nanu olivia phyco plumeria ryuki samsonoak selene skullgrunt skullgruntf sophocles wicke soliera
            zossie mohn officeworker officeworkerf risingstar risingstarf youngathlete youngathletef trialguide
            trialguidef theroyal preschoolers trace chase elaine rainbowrocketgrunt rainbowrocketgruntf
            ultraforestkartenvoy sightseer sightseerf postman bellhop pokemoncenterlady delinquent streetthug""",
    "8": """allister avery ballguy bea bede gloria gordie hop kabu klara leon magnolia marnie melony milo mustard nessa
            oleana opal peony piers raihan rose sonia shielbert sordward victor yellgrunt yellgruntf adaman akari arezu
            calaba cogita irida lian mai rei sabi sanqua volo zisu beni kamado laventon laventon2 gaeric cyllene
            peonia diamondclanmember pearlclanmember securitycorps securitycorpsf leaguestaff leaguestafff railstaff
            freediver pesselle palina melli""",
    "9": """amarys arven atticus briar brassius carmine clavell crispin dendra drayton eri geeta giacomo grusha hassel
            iono jacq katy kieran kofu lacey larry mela nemona ortega penny poppy raifort rika ryme saguaro salvatore
            tulip tyme juliana florian sada turo ogreclan perrin miriam stargrunt stargruntf""",
    "spin": """ash alain liko roy blanche candela spark willow miku toddsnap toddsnap2 ginchiyo hanbei hero hero2
               heroine heroine2 kunoichi kunoichi2 masamune nobunaga oichi ranmaru charm coin arlo cliff sierra""",
}.items():
    for n in names.split():
        BASE_GEN[n] = gen

SPIN_SFX = re.compile(r"^(masters\d*|conquest|anime\d*|unite|go|shuffle|wonderlauncher|isekai)$")
SFX_GEN = {"lgpe": "7", "usum": "7", "pwt": "5", "rse": "3", "rs": "3", "e": "3", "frlg": "3", "hisui": "8",
           "tundra": "8", "lza": "9", "bb": "9", "pokeathlon": "4", "pokestar": "5", "pokestar2": "5",
           "pokestar3": "5", "v": "9", "ai": "9", "contest": "6", "s": "9", "alola": "7", "hoenn": "3", "johto": "2",
           "paldea": "9", "unova": "5", "unova2": "5", "sinnoh": "4", "kalos": "6"}

# Color: hue buckets; skin, outlines and background don't count
COLORS = ["red", "orange", "yellow", "green", "blue", "purple", "pink", "brown", "black", "gray", "white"]


def colors_of(path):
    im = Image.open(path).convert("RGBA")
    inner = im.getchannel("A").filter(ImageFilter.MinFilter(3)).get_flattened_data()  # drop the outer outline
    counts = Counter()
    for (r, g, b, a), ia in zip(im.get_flattened_data(), inner):
        if a < 128 or ia < 128:
            continue
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        h *= 360
        if v < 0.1:
            continue  # outlines
        if 10 <= h <= 45 and 0.12 <= s <= 0.55 and v >= 0.65:
            continue  # skin tone
        if s < 0.18:
            c = "white" if v > 0.85 else "gray" if v > 0.28 else "black"
        elif v < 0.28:
            c = "black"
        elif (h < 45 or h >= 345) and v < 0.62 and h >= 10:
            c = "brown"
        elif h < 12 or h >= 345:
            c = "red"
        elif h < 42:
            c = "orange"
        elif h < 68:
            c = "yellow"
        elif h < 170:
            c = "green"
        elif h < 255:
            c = "blue"
        elif h < 290:
            c = "purple"
        else:
            c = "pink"
        counts[c] += 1
    total = sum(counts.values()) or 1
    top = [c for c, n in counts.most_common(3) if n / total >= 0.2]
    return top or [counts.most_common(1)[0][0]] if counts else []


GROUP_NAMES = re.compile(r"couple|twins|and|team|duo|pair|sisandbro|srandjr|preschoolers|interviewers|hooligans|backers|teammates|jessiejames")


def figures(path, name):
    """1 or 2 (= 2+): large separate figures in the image; pairs/groups also by name."""
    if GROUP_NAMES.search(name.split("-")[0]) and name.split("-")[0] in MIXED | {"backers", "backersf"}:
        return "2"
    a = Image.open(path).convert("RGBA").getchannel("A")
    w, h = a.size
    px = a.load()
    seen, areas = set(), []
    for y in range(h):
        for x in range(w):
            if px[x, y] < 128 or (x, y) in seen:
                continue
            stack, n = [(x, y)], 0
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                n += 1
                for nx in (cx - 1, cx, cx + 1):
                    for ny in (cy - 1, cy, cy + 1):
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny] >= 128:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            areas.append(n)
    big = max(areas, default=0)
    return "2" if sum(1 for n in areas if n >= max(0.2 * big, 60)) >= 2 else "1"


def gender(base, bases):
    if base in GIRLS:
        return "f"
    if base in MIXED:
        return "x"
    m = re.fullmatch(r"(.+?)f(2|jp)?", base)
    if m and (m.group(1) in bases or m.group(1) + "m" in bases):
        return "f"
    return "m"


def main():
    names = server.load_index()
    server.SPRITES, server.SPRITE_SET = names, set(names)
    bd = server.fetch(CLIENT).decode("utf-8", "replace")
    found = re.search(r"BattleAvatarNumbers\s*=\s*(\{.*?\})", bd, re.S)
    assert found, "BattleAvatarNumbers fehlt im Client"
    table = found.group(1)
    menu = {v: int(k) for k, v in re.findall(r"""['"]?(\d+)['"]?\s*:\s*['"]([^'"]+)['"]""", table)
            if 1 <= int(k) <= 293 and int(k) not in (162, 168)}  # exactly the loop in the client's avatar menu
    src = server.fetch(SOURCE).decode("utf-8")
    official = set(re.findall(r"'([a-z0-9-]+)'", src[src.index("const OFFICIAL_AVATARS"):src.index("export const commands")]))
    artists = src[src.index("const OFFICIAL_AVATARS_"):src.index("for (const avatar of")]
    by_artist = set(re.findall(r"'([a-z0-9-]+)'", artists))
    credit = {}  # avatar -> [artist, link]; names and links exactly as in Showdown's /avatar reply
    for key, body in re.findall(r"const OFFICIAL_AVATARS_(\w+) = new Set\(\[(.*?)\]\)", src, re.S):
        who = re.search(rf"OFFICIAL_AVATARS_{key}\.has\(avatar\)\) \{{\s*this\.sendReply\(`\|raw\|\(\$\{{this\.TL`Artist: `\}}(.*?)\)`\)", src, re.S)
        if not who:
            continue
        link = re.search(r'<a href="([^"]+)">([^<]+)</a>', who.group(1))
        entry = [link.group(2), link.group(1)] if link else [who.group(1).strip(), ""]
        for n in re.findall(r"'([a-z0-9-]+)'", body):
            credit[n] = entry

    with ThreadPoolExecutor(8) as ex:
        files = dict(zip(names, ex.map(server.sprite_file, names)))
    bases = {n.split("-")[0] for n in names}
    meta, unknown_gen = {}, []
    for n in names:
        base, _, sfx = n.partition("-")
        g = re.search(r"gen(\d)", sfx)
        if g:
            gen = g.group(1)
        elif SPIN_SFX.match(sfx) or base in ("ash", "liko", "roy"):
            gen = "spin"
        elif sfx in SFX_GEN:
            gen = SFX_GEN[sfx]
        elif n in menu:
            gen = "4" if menu[n] <= 168 else "5"
        elif base in BASE_GEN:
            gen = BASE_GEN[base]
        elif base in menu:
            gen = "4" if menu[base] <= 168 else "5"
        else:
            gen = "?"
            unknown_gen.append(n)
        meta[n] = {
            "g": gender(base, bases),
            "gen": gen,
            "pick": "menu" if n in menu else "cmd" if n in official else "none",
            "ver": "variant" if sfx else "main",
            "src": "artist" if n in by_artist else "game",
            "art": "class" if base in CLASSES else "character",
            "col": colors_of(files[n]),
            "n": figures(files[n], n),
        }
        if n in credit:
            meta[n]["by"] = credit[n]
    server.INDEX.with_name("meta.json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
    print("credited", sum("by" in m for m in meta.values()), "of", len(by_artist))
    for key in ("g", "gen", "pick", "ver", "src", "art", "n"):
        print(key, dict(Counter(m[key] for m in meta.values()).most_common()))
    print("col", dict(Counter(c for m in meta.values() for c in m["col"]).most_common()))
    print("gen unknown:", " ".join(unknown_gen))


if __name__ == "__main__":
    main()
