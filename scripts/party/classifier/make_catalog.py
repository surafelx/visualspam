#!/usr/bin/env python3
"""Rebuild catalog.js (the songs the classifier recognises) from ../setlist.md,
../.youtube-links.json / ../overrides.json and the extra songs listed below.
Run after editing the set list:  python3 make_catalog.py"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTY = HERE.parent

SECTION_TO_CATEGORY = {
    "Everyone knows these": "Everyone",
    "Africa: afrobeats, amapiano, classics": "Africa",
    "Morocco, the Maghreb and Arabic pop": "Arabic & Maghreb",
    "Afghanistan, Persian pop and Bollywood": "Afghan & Persian",
    "China and East Asia": "East Asia",
    "For the 18 to 23 crowd": "Everyone",
    "Dancehall": "Everyone",
    "Reggaeton": "Everyone",
    "Morocco": "Arabic & Maghreb",
    "Uzbekistan": "Central Asia",
    "Central Asia and Russian-language hits": "Central Asia",
}
BOLLYWOOD = ("Panjabi MC", "Daler Mehndi", "Kala Chashma", "Chammak Challo",
             "Badtameez Dil", "London Thumakda", "Naatu Naatu", "A.R. Rahman",
             "Gallan Goodiyaan", "Balam Pichkari", "Lungi Dance", "Desi Girl", "Jhoome Jo Pathaan", "Ghungroo", "The Breakup Song", "Nagada Sang Dhol", "Kajra Re", "Sheila Ki Jawani", "Chaiyya Chaiyya", "Mauja Hi Mauja", "What Jhumka", "Zingaat", "Tesher & Jason Derulo", "AP Dhillon", "Diljit Dosanjh", "Imran Khan", "Guru Randhawa", "Yo Yo Honey Singh", "Harrdy Sandhu")
RECATEGORISE = {"SeeyA – Chocolata": "Balkan & Turkish", "Valy – Let's Dance": "Afghan & Persian"}

EXTRA = """
Balkan & Turkish | Otilia – Bilionera
Balkan & Turkish | Inna – Hot
Balkan & Turkish | Inna – Yalla
Balkan & Turkish | Inna – Amazing
Balkan & Turkish | Akcent – That's My Name
Balkan & Turkish | Akcent – Kylie
Balkan & Turkish | Morandi – Angels
Balkan & Turkish | Fly Project – Toca Toca
Balkan & Turkish | Andra & Mara – Sweet Dreams
Balkan & Turkish | Elena – Mamma Mia
Balkan & Turkish | Dan Balan – Chica Bomb
Balkan & Turkish | Minelli – Rampampam
Balkan & Turkish | Azis – Sen Trope
Balkan & Turkish | Mandinga – Zaleilah
Balkan & Turkish | Tarkan – Şımarık
Balkan & Turkish | Tarkan – Dudu
Balkan & Turkish | Mustafa Sandal – İsyankar
Balkan & Turkish | Hadise – Düm Tek Tek
Afghan & Persian | Arash ft. Helena – Dooset Daram
Afghan & Persian | Arash ft. Helena – Pure Love
Afghan & Persian | Arash – Temptation
Afghan & Persian | Arash – Tike Tike Kardi
Afghan & Persian | Valy – Zim Zim
Afghan & Persian | Sasy – Gentleman
Afghan & Persian | Sorosh Moheb – Mast Attan
Arabic & Maghreb | Shaggy, Mohombi, Faydee & Costi – Habibi I Need Your Love
Arabic & Maghreb | Ahmed Chawki ft. Pitbull – Habibi I Love You
Arabic & Maghreb | Massari – Real Love
Everyone | Mohombi – Bumpy Ride
Everyone | Flo Rida ft. T-Pain – Low
Everyone | Flo Rida – Good Feeling
Everyone | Pitbull ft. John Ryan – Fireball
Everyone | David Guetta ft. Akon – Sexy Chick
Everyone | Akon ft. Eminem – Smack That
Everyone | Akon – Right Now Na Na Na
Everyone | Taio Cruz – Dynamite
Everyone | Usher ft. Pitbull – DJ Got Us Fallin' in Love
Everyone | Nelly Furtado ft. Timbaland – Promiscuous
Everyone | Timbaland – The Way I Are
Everyone | The Black Eyed Peas – Pump It
Everyone | Justin Timberlake – SexyBack
Everyone | Justin Timberlake – Can't Stop the Feeling
Everyone | Kesha – TiK ToK
Everyone | Macklemore & Ryan Lewis – Can't Hold Us
Everyone | DJ Snake & Lil Jon – Turn Down for What
Everyone | Shakira – Whenever Wherever
Everyone | Rihanna – Only Girl
Everyone | Rihanna – Pon de Replay
Everyone | Beyoncé – Single Ladies
Everyone | Lady Gaga – Poker Face
Everyone | Lady Gaga – Just Dance
Everyone | Bruno Mars – 24K Magic
Everyone | Pharrell Williams – Happy
Everyone | Ed Sheeran – Shape of You
Everyone | Camila Cabello – Havana
Everyone | Daft Punk – Get Lucky
Everyone | Daft Punk – One More Time
Everyone | Calvin Harris – Summer
Everyone | Calvin Harris & Rihanna – This Is What You Came For
Everyone | Swedish House Mafia – Don't You Worry Child
Everyone | Ricky Martin – Livin' la Vida Loca
Everyone | Marc Anthony – Vivir Mi Vida
Everyone | Daddy Yankee & Snow – Con Calma
Everyone | ABBA – Gimme Gimme Gimme
Everyone | ABBA – Dancing Queen
Everyone | Earth, Wind & Fire – September
Everyone | Whitney Houston – I Wanna Dance with Somebody
Everyone | OutKast – Hey Ya
Everyone | Haddaway – What Is Love
Everyone | Corona – The Rhythm of the Night
Everyone | Eiffel 65 – Blue
Everyone | Bomfunk MC's – Freestyler
Everyone | House of Pain – Jump Around
Everyone | The Weeknd – Starboy
Everyone | The Weeknd – Can't Feel My Face
Everyone | The Weeknd – Save Your Tears
Everyone | The Weeknd – I Feel It Coming
Everyone | Drake – One Dance
Everyone | Drake – Hotline Bling
Everyone | Drake – God's Plan
Everyone | Drake – Nice For What
Everyone | Drake – In My Feelings
Everyone | Drake – Controlla
Everyone | Travis Scott – SICKO MODE
Everyone | Travis Scott – goosebumps
Everyone | Travis Scott – FE!N
Everyone | Kendrick Lamar – HUMBLE
Everyone | Kendrick Lamar – Not Like Us
Everyone | Post Malone – rockstar
Everyone | Post Malone & Swae Lee – Sunflower
Everyone | Future – Mask Off
Everyone | Kanye West – Stronger
Everyone | Lil Nas X & Jack Harlow – INDUSTRY BABY
Everyone | Cardi B, Bad Bunny & J Balvin – I Like It
Everyone | Doja Cat – Say So
Everyone | Doja Cat – Paint The Town Red
Everyone | Justin Bieber – Sorry
Everyone | Chris Brown – Under The Influence
Everyone | Harry Styles – As It Was
Everyone | Sabrina Carpenter – Espresso
Everyone | Beyoncé – CUFF IT
Everyone | Nicki Minaj – Starships
Everyone | Bad Bunny – Tití Me Preguntó
"""


def entry(song, category, yt=""):
    if "–" in song:
        artist, title = [p.strip() for p in song.split("–", 1)]
    else:
        artist, title = "", song
    parens = re.findall(r"\(([^)]*)\)", title)
    main = re.sub(r"\([^)]*\)", " ", title).strip()
    titles = [main]
    # "(Little Apple)" after a non-Latin title is a second name for the same song
    if re.search(r"[^\x00-\x7f]", main):
        titles += [p for p in parens if not p.lower().startswith("from ")]
    return {"name": song, "artist": artist, "titles": titles, "yt": yt, "category": category}


def main():
    links = {}
    for name in (".youtube-links.json", "overrides.json"):
        p = PARTY / name
        if p.exists():
            links.update(json.loads(p.read_text("utf-8")))
    out, section = [], ""
    for line in (PARTY / "setlist.md").read_text("utf-8").splitlines():
        if line.startswith("## "):
            section = re.sub(r"\s*\(\d+\)$", "", line[3:].strip())
        m = re.match(r"\s*-\s*\[.\]\s*(.+)", line)
        if not m:
            continue
        song = m.group(1).strip()
        cat = SECTION_TO_CATEGORY.get(section, "Unsorted")
        if song.startswith(BOLLYWOOD):
            cat = "Bollywood"
        cat = RECATEGORISE.get(song, cat)
        yt = links.get(song, {}).get("title", "")
        if song.lower().startswith("an attan track"):
            out.append({"name": "Attan", "artist": "", "titles": ["attan"], "yt": yt, "category": cat})
        else:
            out.append(entry(song, cat, yt))
    for line in EXTRA.strip().splitlines():
        cat, song = [p.strip() for p in line.split("|", 1)]
        if any(e["name"] == song for e in out):   # now in the set list itself
            continue
        out.append(entry(song, cat))
    (HERE / "catalog.js").write_text(
        "// Generated by make_catalog.py. Do not edit by hand.\nwindow.CATALOG = "
        + json.dumps(out, ensure_ascii=False, indent=0) + ";\n", "utf-8")
    print(f"catalog.js: {len(out)} songs")


if __name__ == "__main__":
    main()
