# VidCurator – plán úprav

- [ ] Trvalá historie akcí i po restartu.
- [ ] Bezpečné vrácení fyzicky přesunutých souborů (kontrola kolizí).
- [ ] Počítadlo zpracovaných videí za aktuální relaci.
- [x] Náhledy 25 %, 50 %, 75 % v potvrzení vrácení akce (ověřit v Ubuntu).

## Výkon a galerie
- [ ] Přednačítat další neoznačené video na pozadí během přehrávání aktuálního, bez narušení přehrávání.
- [ ] Předem generovat časové náhledy následujících videí na pozadí, pokud jsou povolené; upřednostnit aktuální a nejbližší další video.
- [ ] Dočasná disková cache náhledů galerie i časové osy s přežitím restartu, nikoli trvalý archiv.
  - Náhledy připravovat průběžně na pozadí při sledování aktuálního videa, přednostně pro nejbližší další neoznačená videa. Při vyšším zatížení práci pozastavit; přehrávání a odezva mají vždy přednost.
  - Při zavření programu cache zachovat pro pokračování třídění.
  - Po úspěšném Dokončit automaticky odstranit cache úspěšně přesunutých souborů; při částečném dokončení zachovat náhledy zbývajících souborů.
  - Kontrolovat změny zdrojových souborů a neplatné náhledy.
  - V Nastavení umožnit ruční vymazání celé cache a nastavení maximální velikosti.
  - Nejprve samostatně otestovat cache galerie, plynulost přehrávání a zatížení CPU, RAM a disku; poté rozšířit na časovou osu. Přednačítání samotných videí testovat odděleně.
- [ ] Galerie slouží primárně ke kontrole označených a neoznačených videí, nikoli jako hlavní rozhraní třídění.
- [ ] Generování náhledů na pozadí s nízkou prioritou CPU/I/O, nejvýše jeden pracovní proces, omezený počet vláken a prodlevy mezi úlohami; přehrávání a odezva UI mají přednost.
- [x] Filtr galerie Všechna / Označená / Neoznačená (výchozí Všechna, nejnovější označení nahoře; ověřit GUI).

## Další úpravy rozhraní
- [ ] Vlastní kompaktní tmavé záhlaví okna, případně sloučené s horním panelem nástrojů. Zachovat minimalizaci, maximalizaci, zavření, přetahování, změnu velikosti, dvojklik a přichytávání k okrajům obrazovky; ověřit na Linuxu.
- [ ] Změna pořadí cílových složek přetažením tlačítek.
- [ ] U názvu otevřené složky zobrazit počet a celkovou velikost načtených médií.

## Třídění ve fullscreenu
- [ ] Přidat automaticky skrývané ovládání přímo přes video, bez opuštění fullscreenu.
  - Zobrazit při najetí myši ke spodnímu okraji; při odjetí mimo ovládání skrýt po nastavitelné prodlevě (výchozí 1 s, samostatná možnost 0,2 s a dále od 0,5 s v krocích po 0,5 s; volba v Nastavení). Během práce s posuvníkem nebo tlačítky neskrývat.
  - V Nastavení přidat trvale ukládanou volbu automatického skrývání fullscreen lišty (výchozí zapnuto); při vypnutí zůstane lišta stále viditelná.
  - Úplně průhledné okolí ovládacích prvků: žádný panel, rámeček ani ztmavovací gradient.
  - Umístit ovládání co nejníže, cca 5–10 px od spodního okraje. Dole řada kategorií, těsně nad ní tenký časový posuvník a vpravo aktuální čas / celková délka (např. 01:24 / 03:42), čitelný díky jemnému stínu.
  - Kategorie dynamicky přebírat z hlavního okna včetně pořadí a barev, ale ve fullscreenu zobrazovat pouze názvy, bez počtů a velikostí souborů; synchronizovat jejich stav.
  - Kliknutí na kategorii pouze označí video, respektuje nastavení automatického přechodu a přehrávání dalšího videa. Fullscreen zůstává aktivní. Žádné fyzické přesuny bez Dokončit.
  - Posuvník umožňuje kliknutí i tažení; synchronizovat s přehrávačem.
  - Bez tlačítek přehrát/pauza, hlasitost, předchozí/další apod. Zachovat pravé tlačítko pro pauzu/přehrávání, kolečko pro posun dle zvoleného intervalu a stávající klávesové zkratky. Dvojklik nebo Esc ukončí fullscreen.
  - Ověřit překryv nad QVideoWidget v Linuxu, průhlednost, ovládání myší, změny rozlišení, synchronizaci a návrat do normálního okna. Pokud nativní fullscreen nepodporuje spolehlivý překryv, použít vlastní fullscreen kontejner.

## Nízká priorita
- [ ] Vlastní klávesové zkratky v nastavení.
- [ ] Volitelné automatické pozastavení videa při přepnutí do jiné aplikace; po návratu zůstane pozastavené do ručního spuštění.
