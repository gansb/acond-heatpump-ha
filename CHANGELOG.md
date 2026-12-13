# Changelog

Všechny významné změny v tomto projektu jsou dokumentovány zde.

Formát vychází z [Keep a Changelog](https://keepachangelog.com/),
projekt používá [sémantické verzování](https://semver.org/lang/cs/).

## [2.1.0] - UNRELEASED

### Přidáno
- Nastavitelné meze termostatu TUV (min/max) v možnostech integrace
  (výchozí 10/46 °C, povolený rozsah 10–70 °C); chybová hláška při neplatném rozsahu.
- Pouze pro čtení senzory rozšířených registrů 30019–30076: příkon a topný výkon (W),
  COP/SCOP, teploty (vysokotlaká/nízkotlaká strana, sací, výfuková, T02),
  provozní doby a minuty (kompresor, ventilátor, reverzní ventil, čerpadlo, bivalence 1/2),
  celkové energie TES/EES (32bit, ×0,1 kWh), denní energie TED/EED (×0,1 kWh,
  reset o půlnoci), otáčky kompresoru a ventilátoru (%), kroky EEV, čísla poruch,
  tichý režim a jeho okno, manuální ohřev, reset PLC, stav komponent,
  třída výkonu a počet startů kompresoru.
- Jednotky a interpretace vybraných registrů opraveny podle reference
  (pavorlechre/homeassistant-acond); energie chlazení (30069–30074) bez senzorů,
  dokud nejsou ověřitelné.
- Při spuštění se každý rozšířený registr (30019+) prozkoumá zvlášť; registr,
  který firmware nemá (Modbus výjimka „illegal data address"), se nečte a jeho
  senzory se nevytvoří. Čtení pak probíhá jen podpořenými bloky a při chybě
  bloku se zachovají poslední hodnoty.
- Testy: limity TUV z možností, zamítnutí hodnoty nad maximem, validační chyba nesmyslného rozsahu,
  hodnoty rozšířených senzorů proti simulovanému TČ.

## [2.0.0] - 2026-11-16

### Změněno
- Projekt je nově **integrace pro HACS** (`custom_components/acond_heatpump`) místo YAML balíčku:
  nastavení přes UI (adresa, port, Modbus ID, interval čtení, volitelný 2. okruh a solanka),
  vlastní Modbus TCP klient bez dalších Python závislostí, čtení všech registrů dvěma dotazy.
- Stavy selectů jsou klíče nezávislé na jazyce (`auto`, `heat_pump`, … / `acondtherm`, `equitherm`, `manual`),
  zobrazované názvy jsou přeložené (čeština, angličtina).
- SVG pro dashboard servíruje integrace na `/acond_heatpump/…`, kopírování do `/config/www` odpadá.
- YAML balíček přesunut do `legacy/packages/acond.yaml`.

### Přidáno
- Termostat a senzory 2. okruhu, oběh okruhu 2 a solanky (volitelně), stav topí/nečinný u termostatů.
- Ikona integrace (`brand/`), HACS metadata, GitHub Actions (HACS, hassfest, testy), testy proti simulovanému TČ.

## [1.0.0] - 2026-11-16

### Přidáno
- YAML balíček `packages/acond.yaml`: Modbus TCP hub, senzory (input 30001–30018,
  holding 40006), termostaty okruhu 1 a TUV, binární senzory z bitů `TC_status`,
  `select` režimu TČ a typu regulace, `number` žádané zpátečky.
- Ilustrovaná záložka dashboardu se schématem systému a živými hodnotami
  (samostatná verze pro počítač a telefon, animace ventilátoru, upozornění na poruchu)
  a grafy teplot a provozu za 24 h.
