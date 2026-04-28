# Project Requirements Document (PRD)

## Porównanie implementacji pamięci długoterminowej w agentach AI

*Praca magisterska — Kasia Grzanka — kwiecień 2026*

---

## 1. Opis projektu

### 1.1. Kontekst

Współczesne agenty oparte o duże modele językowe (LLM) z natury operują w ramach okna kontekstu — wszystko, co wykracza poza ten zakres, zostaje "zapomniane" pomiędzy interakcjami. W praktyce oznacza to, że agent bez dodatkowego mechanizmu pamięci długoterminowej nie potrafi wykorzystać wiedzy zebranej w poprzednich rozmowach, traci spójność osobowości, nie aktualizuje informacji o użytkowniku i powtarza te same pytania.

W odpowiedzi na ten problem w literaturze i w praktyce inżynierskiej rozwinęły się różne podejścia do pamięci długoterminowej: od prostego podejścia "bez pamięci" (kontrolnego), przez pamięć wektorową opartą o RAG nad embeddingami, aż po pamięć grafową, w której informacje są reprezentowane jako encje i relacje w grafie wiedzy. Każde z tych podejść ma odmienną charakterystykę — inny koszt, inną podatność na błędy, inną zdolność do rozwiązywania konfliktów informacji.

Mimo dynamicznego rozwoju tego obszaru, w literaturze brakuje kontrolowanego porównania tych podejść w ramach jednego, spójnego środowiska eksperymentalnego — takiego, w którym wszystkie zmienne poza typem pamięci pozostają stałe. Większość prac koncentruje się na pojedynczym podejściu lub używa zadań mało reprezentatywnych dla rzeczywistych przypadków użycia.

### 1.2. Problem badawczy

Praca odpowiada na pytanie badawcze: jak różne reprezentacje pamięci długoterminowej (brak pamięci, pamięć wektorowa, pamięć grafowa) wpływają na jakość odpowiedzi agenta konwersacyjnego w scenariuszach typowych dla rzeczywistych zastosowań — w tym przy sprzecznych informacjach, aktualizacjach faktów i długim horyzoncie czasowym?

### 1.3. Uzasadnienie podejścia

Aby porównanie było rzetelne, projekt zakłada zbudowanie jednego modułowego systemu z abstrakcyjnym interfejsem pamięci. Pozwoli to wymieniać tylko backend pamięci, zachowując identyczny LLM, identyczne prompty, identyczne scenariusze testowe i identyczny harness ewaluacyjny. W ten sposób różnice w wynikach można jednoznacznie przypisać typowi pamięci, a nie modelowi językowemu.

Drugą kluczową decyzją metodologiczną jest rezygnacja z zadania kreatywnego (np. asystent kulinarny) na rzecz celowo zaprojektowanych scenariuszy stress-testowych opartych o realne dane konwersacyjne. Takie scenariusze pokazują, gdzie każdy typ pamięci radzi sobie dobrze, a gdzie zawodzi — co jest sednem pracy.

Trzecią istotną decyzją jest kolejność prac: najpierw budujemy i weryfikujemy testami jednostkowymi wszystkie trzy implementacje pamięci (faza implementacyjna), a dopiero potem — gdy mamy pewność, że każda z nich działa poprawnie w izolacji — przechodzimy do scenariuszy stress-testowych i ewaluacji (faza ewaluacyjna). Pozwala to oddzielić błędy implementacyjne od rzeczywistych ograniczeń każdego podejścia.

Jako silnik agenta wybrano Gemini 2.5 Pro przez Google AI Studio API. Wybór ten jest uzasadniony bardzo dużym oknem kontekstu (1M tokenów), które jest szczególnie istotne w scenariuszu długiego horyzontu, oraz dostępnością przez darmowy tier API, co pozwala przeprowadzić projekt bezkosztowo. Wybór modelu pozostaje stały dla wszystkich trzech backendów pamięci.

---

## 2. Cel projektu

### 2.1. Cel główny

Ilościowe i jakościowe porównanie trzech implementacji pamięci długoterminowej (brak pamięci, pamięć wektorowa, pamięć grafowa) w jednolitym środowisku eksperymentalnym oraz sformułowanie wniosków dotyczących trade-offów między tymi podejściami.

### 2.2. Cele szczegółowe

- Zaprojektowanie i implementacja abstrakcyjnego interfejsu pamięci pozwalającego na podmianę backendu bez zmiany pozostałych elementów systemu.
- Implementacja trzech backendów pamięci (NoMemory, Vector, Graph) wraz z zestawem testów jednostkowych weryfikujących poprawność każdego z nich w izolacji.
- Zaprojektowanie zestawu trzech scenariuszy stress-testowych obejmujących typowe przypadki obciążenia pamięci: sprzeczne fakty, aktualizacje czasowe, długi horyzont.
- Wykorzystanie publicznie dostępnego zbioru danych konwersacyjnych (LoCoMo) jako podstawy scenariuszy testowych — zamiast danych syntetycznych.
- Zdefiniowanie zestawu metryk ewaluacyjnych (poprawność, kompletność, latencja, koszt) i zbudowanie automatycznego harnessu pomiarowego.
- Przeprowadzenie eksperymentów, analiza wyników i sformułowanie wniosków o tym, kiedy stosować które podejście do pamięci.

### 2.3. Kryteria sukcesu

- Działający system, w którym wymiana backendu pamięci sprowadza się do zmiany jednej linii konfiguracji.
- Trzy backendy pamięci pokryte testami jednostkowymi (kontrakt MemoryInterface zweryfikowany dla każdej implementacji).
- Trzy dobrze zdefiniowane scenariusze stress-testowe z jasnym ground truth, każdy z 30–50 zapytaniami ewaluacyjnymi.
- Powtarzalne wyniki eksperymentów (możliwość ponownego uruchomienia z tym samym wynikiem przy ustalonym seedzie).
- Wnioski dotyczące każdego z trzech podejść poparte konkretnymi danymi liczbowymi.

---

## 3. Zakres projektu

### 3.1. Komponenty implementowane od zera

#### Warstwa pamięci

- **MemoryInterface** — abstrakcyjna klasa bazowa definiująca kontrakt: `store(event)`, `retrieve(query, k)`, `update(fact_id, new_value)`, `wipe()`.
- **NoMemoryStore** — implementacja kontrolna: nic nie zapamiętuje, retrieve zawsze zwraca pustą listę. Pozwala zmierzyć "punkt zerowy" — co LLM robi tylko z bieżącego kontekstu.
- **VectorMemoryStore** — implementacja oparta o ChromaDB: chunkowanie zdarzeń, generowanie embeddingów, top-k retrieval na podstawie podobieństwa kosinusowego.
- **GraphMemoryStore** — implementacja oparta o Graphiti (z driverem Gemini): ekstrakcja encji i relacji z konwersacji, budowa temporalnego grafu wiedzy, retrieval przez przeszukiwanie grafu.

#### Testy jednostkowe (faza implementacyjna)

Każdy backend pamięci musi przejść ten sam zestaw testów kontraktowych zanim trafi do harnessu ewaluacyjnego. Testy są pisane przeciw `MemoryInterface`, więc identyczne dla wszystkich trzech implementacji.

- `test_store_and_retrieve` — zapisz fakt, odczytaj go z powrotem.
- `test_retrieve_top_k` — zapisz N faktów, sprawdź, że `retrieve(query, k)` zwraca k najtrafniejszych.
- `test_update` — zapisz fakt, zaktualizuj go, sprawdź, że retrieve zwraca nową wartość.
- `test_wipe` — zapisz fakty, wywołaj `wipe()`, sprawdź, że retrieve zwraca pustą listę.
- `test_empty_retrieve` — retrieve na pustej pamięci zwraca pustą listę bez błędu.
- `test_agent_smoke` — agent z każdym backendem odpowiada na proste pytanie ("Cześć, mam na imię Anna" → "Jak mam na imię?") — kontrola, że całość pipeline'u się spina.

#### Warstwa agenta

- **Agent** — klasa łącząca LLM z wybranym backendem pamięci; obsługuje pojedynczy turn rozmowy: pobiera kontekst z pamięci, formatuje prompt, wywołuje LLM, zapisuje wynik do pamięci.
- **LLMClient** — cienka warstwa abstrakcji nad Google AI Studio SDK; ujednolica wywołania niezależnie od dostawcy.
- **PromptManager** — centralne miejsce dla promptów (systemowych, retrieval, ekstrakcji), pozwala zachować je identyczne między backendami.

#### Warstwa ewaluacji (faza ewaluacyjna)

- **ScenarioLoader** — wczytuje scenariusze testowe (historia konwersacji + zestaw zapytań ewaluacyjnych z ground truth).
- **ExperimentRunner** — uruchamia agenta na scenariuszu z wybranym backendem, zbiera odpowiedzi, mierzy latencję i koszt tokenów.
- **MetricsCalculator** — liczy metryki: poprawność (LLM-as-judge + exact match dla faktów), kompletność, latencja p50/p95, koszt na zapytanie.
- **ResultsAggregator** — agreguje wyniki z wielu uruchomień, generuje tabele i wykresy porównawcze (matplotlib/seaborn).
- **Cache LLM** — lokalny cache odpowiedzi LLM kluczowany hashem promptu; pozwala uruchamiać harness ponownie bez kosztu i bez opóźnień (kluczowe przy strojeniu metryk i obchodzeniu rate limitów free tieru).
- **Rate limiter** — kontrola liczby zapytań na minutę / dzień, by zmieścić się w darmowym tierze Google AI Studio (z exponential backoff przy błędach 429).

#### Scenariusze stress-testowe (3 typy)

Świadomie ograniczamy zakres do trzech typów stress-testów, które dają największy kontrast między backendami pamięci. Dwa pozostałe (przełączanie kontekstu, wnioskowanie wieloetapowe) trafiają do sekcji "Dalsze prace".

- **Sprzeczne informacje (conflicting facts)** — użytkownik podaje sprzeczne dane w różnych momentach rozmowy; agent powinien używać najnowszej.
- **Aktualizacja temporalna (temporal updates)** — fakty zmieniają się w czasie (np. praca, miejsce zamieszkania); agent ma odpowiadać zgodnie z aktualnym stanem.
- **Długi horyzont (long horizon)** — informacja podana setki turnów wcześniej musi zostać przywołana; rozmowy świadomie przekraczają wykorzystywaną część okna kontekstu, by odróżnić rolę pamięci długoterminowej od kontekstu sesyjnego.

#### Parametry eksperymentu

- Każdy scenariusz: 30–50 zapytań ewaluacyjnych z ground truth.
- Każde zapytanie uruchamiane 2 razy (do oszacowania wariancji).
- Każdy backend mierzony osobno — łącznie 3 backendy × 3 scenariusze × 30–50 zapytań × 2 powtórzenia.
- Pełne logowanie: zapytanie, retrieved memory, odpowiedź, tokeny, latencja, ocena.

### 3.2. Komponenty wykorzystywane jako gotowe (off-the-shelf)

- **LLM**: Gemini 2.5 Pro przez Google AI Studio API (free tier wystarcza w przeważającej części projektu; w razie potrzeby paid tier jako fallback).
- **SDK LLM**: `google-genai` (Python SDK Google) — oficjalny klient.
- **Embeddingi**: Google `text-embedding-004` — natywnie współpracuje z Gemini, dostępny w tym samym API.
- **Pamięć wektorowa**: ChromaDB jako baza wektorowa (embedded mode, bez osobnej infrastruktury).
- **Pamięć grafowa**: Graphiti — open-source framework do temporalnych grafów wiedzy dla agentów; wykorzystuje wbudowany GeminiClient.
- **Graph storage**: Neo4j Community Edition (uruchamiany lokalnie w Dockerze) — wymagany przez Graphiti.
- **Dataset konwersacyjny**: LoCoMo (long-conversation memory benchmark).
- **Analiza danych**: pandas, numpy.
- **Wizualizacja**: matplotlib, seaborn.
- **Walidacja konfiguracji**: pydantic / pydantic-settings.
- **Testy jednostkowe**: pytest.

### 3.3. Główne flow systemu

#### Flow 0 — Walidacja backendu (faza implementacyjna)

- Uruchomienie pakietu testów jednostkowych dla wybranego backendu pamięci.
- Smoke test agenta z prostym scenariuszem 2–3 turnów ("Cześć, mam na imię X" → "Jak mam na imię?").
- Warunek: backend przechodzi flow 0 zanim wejdzie do flow 1.

#### Flow 1 — Setup eksperymentu (faza ewaluacyjna)

- Wczytanie pliku konfiguracyjnego (backend pamięci, model LLM, scenariusz, parametry retrievera, klucz API Google).
- Inicjalizacja agenta z wybranym backendem pamięci.
- Wczytanie historii konwersacji ze scenariusza i zasilenie nią pamięci agenta ("priming"), z respektowaniem rate limitów.

#### Flow 2 — Pomiar

- Iteracja po zestawie zapytań ewaluacyjnych ze scenariusza.
- Dla każdego zapytania: retrieval z pamięci → wywołanie Gemini → zapis odpowiedzi, latencji i zużycia tokenów.
- Porównanie odpowiedzi z ground truth (LLM-as-judge na Gemini + reguły deterministyczne dla wartości liczbowych/dat).
- Zapis surowych wyników do pliku JSON/Parquet z pełnym śladem (zapytanie, kontekst pobrany z pamięci, odpowiedź, ocena).

#### Flow 3 — Analiza i raportowanie

- Agregacja wyników z trzech backendów × wszystkie scenariusze.
- Generowanie tabel porównawczych i wykresów (boxploty latencji, słupki dokładności per scenariusz, scatter koszt vs jakość).
- Eksport w formie gotowej do wklejenia do tekstu pracy magisterskiej.

---

## 4. Co NIE wchodzi w zakres projektu

W celu utrzymania pracy w realistycznym zakresie czasowym i tematycznym, świadomie wyłączamy z projektu następujące elementy:

### 4.1. Eksperymenty i podejścia

- Trening lub fine-tuning własnego LLM ani modelu embeddingów — używamy wyłącznie modeli pretrenowanych przez API.
- Implementacja własnej bazy wektorowej, własnej bazy grafowej ani własnego algorytmu retrievera od zera.
- Hybrydowe podejścia łączące pamięć wektorową i grafową — porównujemy je rozdzielnie, by wnioski były czytelne.
- Pamięć multimodalna (obrazy, audio, wideo) — pozostajemy przy tekście.
- Symulacje wieloagentowe i koordynacja agentów.

### 4.2. Inżynieria i produkt

- Interfejs użytkownika (UI/web app) — system pozostaje narzędziem badawczym uruchamianym z linii poleceń.
- Wdrożenie produkcyjne, hosting, autoskalowanie.
- Optymalizacja kosztów infrastruktury i pamięci pod obciążeniem produkcyjnym.
- Bezpieczeństwo, autentykacja, kontrola dostępu — system działa lokalnie w środowisku badawczym.
- Pełna pipeline CI/CD, monitoring produkcyjny.

### 4.3. Zakres badawczy poza pracą magisterską

- Scenariusze stress-testowe wykraczające poza wybrane trzy: przełączanie kontekstu (context switching) i wnioskowanie wieloetapowe (multi-hop reasoning) — naturalne kierunki kontynuacji pracy.
- Dodatkowe datasety konwersacyjne (MSC, PersonaChat, DialogSum) — walidacja zewnętrzna wniosków poza LoCoMo.
- Porównanie więcej niż trzech podejść do pamięci (np. pamięć hierarchiczna, episodyczna, hybrydowa wektor+graf).
- Eksperymenty na wielu modelach LLM równolegle (np. powtórzenie eksperymentu na Claude / GPT, by potwierdzić, że wnioski są niezależne od modelu).
- Badania z udziałem użytkowników (user study) — ewaluacja opiera się na ground truth i LLM-as-judge.

---

## 5. Stos technologiczny

| Kategoria | Wybór | Uzasadnienie |
|---|---|---|
| Język programowania | Python 3.11+ | Standard de facto w ekosystemie LLM/ML; kompatybilność ze wszystkimi wybranymi bibliotekami. |
| LLM | Gemini 2.5 Pro (Google AI Studio) | Bardzo duże okno kontekstu (1M tokenów) korzystne w scenariuszu długiego horyzontu; dostęp przez darmowy tier API pozwala przeprowadzić projekt bez kosztów; konsystentny przez całe eksperymenty. |
| SDK LLM | `google-genai` (Python SDK) | Oficjalny klient Google dla Gemini; obsługa pomiaru tokenów i streamingu. |
| Embeddingi | Google `text-embedding-004` | Natywna integracja z Gemini i Google AI Studio; brak dodatkowego dostawcy. |
| Baza wektorowa | ChromaDB (embedded) | Open-source, zero-config, idealna do badań; brak narzutu infrastrukturalnego. |
| Pamięć grafowa | Graphiti (z GeminiClient) | Open-source framework od Zep AI; temporalny graf wiedzy zaprojektowany pod pamięć agentów; obsługuje Gemini natywnie. |
| Baza grafowa | Neo4j 5 Community (Docker) | Wymagany backend dla Graphiti; uruchamiany lokalnie przez docker-compose. |
| Rate limiter / backoff | tenacity | Obsługa exponential backoff przy błędach 429; krytyczna przy pracy w darmowym tierze API. |
| Walidacja konfiguracji | pydantic, pydantic-settings | Typowane konfiguracje eksperymentów; zmniejsza ryzyko błędów konfiguracyjnych. |
| Logowanie | loguru | Czytelne logi z minimalną konfiguracją; istotne dla debugowania długich uruchomień. |
| Testy | pytest, pytest-asyncio | Standard w ekosystemie Python; testy kontraktowe MemoryInterface i logiki harnessu. |
| Analiza danych | pandas, numpy | Agregacja wyników eksperymentów, transformacje tabel. |
| Wizualizacja | matplotlib, seaborn | Generowanie wykresów do pracy magisterskiej. |
| LLM-as-judge | Gemini 2.5 Pro (osobna konfiguracja) | Automatyczna ocena poprawności odpowiedzi; ten sam model co agent zapewnia spójność. |
| Dataset | LoCoMo | Publicznie dostępne realne konwersacje; LoCoMo jest standardem w benchmarkach pamięci długoterminowej. |
| Zarządzanie zależnościami | uv (lub poetry) | Szybka, deterministyczna instalacja; lock-file gwarantuje powtarzalność. |
| Konteneryzacja | Docker + docker-compose | Uruchomienie Neo4j i ewentualnie ChromaDB jako serwisy. |
| Wersjonowanie kodu | Git + GitHub | Standardowe; oddzielne tagi/branch dla wersji eksperymentów. |
| Notebooki analizy | Jupyter / marimo | Eksploracja wyników i prototypowanie wykresów. |

---

## 6. Plan czasowy

Plan zakłada pracę w trybie 15–20 godzin tygodniowo (typowy reżim studencki) i wykorzystanie asysty AI w fazie implementacji. Asysta AI obejmuje generowanie kodu, refaktoryzację, testy jednostkowe oraz pomoc redakcyjną przy fragmentach pracy — projektowanie eksperymentu, dobór scenariuszy, interpretacja wyników i tekst pracy pozostają samodzielną pracą autorki.

Harmonogram dzieli się na dwie wyraźne fazy. **Faza implementacyjna (tygodnie 1–4)** kończy się trzema działającymi i zwalidowanymi testami jednostkowymi backendami pamięci — bez tego nie wchodzimy w eksperymenty. **Faza ewaluacyjna (tygodnie 5–13)** buduje na tym fundamencie pełny harness, scenariusze i pomiary.

### 6.1. Harmonogram tygodniowy

#### Faza implementacyjna — zbudować wszystkie 3 backendy i zwalidować testami

| Tydzień | Działania | Rezultat | Tryb pracy |
|---|---|---|---|
| 1 | Szkielet projektu (uv, struktura katalogów, konfiguracja, logowanie). LLMClient + integracja z Gemini API. MemoryInterface (kontrakt). NoMemoryStore + komplet testów jednostkowych. Smoke test agent + NoMemoryStore. | Działający szkielet. Pierwszy backend (NoMemory) zwalidowany testami. | Z asystą AI |
| 2 | VectorMemoryStore na ChromaDB (chunkowanie, embeddingi text-embedding-004, retrieval). Komplet testów jednostkowych przeciw MemoryInterface. Smoke test agent + VectorMemoryStore na 3-turnowym mini-scenariuszu. | Drugi backend (Vector) działa i przechodzi testy. | Z asystą AI |
| 3 | Neo4j w Dockerze, Graphiti z GeminiClient, GraphMemoryStore. Komplet testów jednostkowych. Smoke test agent + GraphMemoryStore. Zestawienie: ten sam `test_agent_smoke` przechodzi na 3 backendach. | Wszystkie 3 backendy działają i są zwalidowane. Pewność, że dalsze różnice w wynikach nie wynikają z błędów implementacji. | Z asystą AI |
| 4 | Cache LLM, rate limiter z exponential backoff, ScenarioLoader dla LoCoMo. Pierwszy mini-eksperyment: 5 zapytań × 3 backendy na próbce LoCoMo. Równolegle: rozpoczęcie wstępu i przeglądu literatury w pracy. | Pełny pipeline end-to-end na realnych danych. Pierwsze rozdziały tekstu pracy w wersji roboczej. | Z asystą AI + pisanie samodzielnie |

#### Faza ewaluacyjna — eksperymenty, analiza, pisanie pracy

| Tydzień | Działania | Rezultat | Tryb pracy |
|---|---|---|---|
| 5 | ExperimentRunner, MetricsCalculator, LLM-as-judge. Definicja 3 scenariuszy stress-testowych, przygotowanie ground truth dla każdego (30–50 zapytań × scenariusz). | Pełny harness ewaluacyjny gotowy. Scenariusze i ground truth zdefiniowane. | Samodzielnie + drobne fixy z AI |
| 6–7 | Uruchomienie pełnych eksperymentów (3 backendy × 3 scenariusze × 30–50 zapytań × 2 powtórzenia). Kontrola jakości wyników, ewentualne re-runy. Pisanie metodologii. | Komplet wyników surowych zarchiwizowany. Rozdział metodologii w wersji roboczej. | Samodzielnie |
| 8–9 | Analiza wyników, generowanie wykresów porównawczych, pisanie rozdziału wyników. Pisanie dyskusji i wniosków. Sformułowanie odpowiedzi na pytanie badawcze. | Pełna wersja robocza pracy magisterskiej z wynikami. | Samodzielnie + asysta AI przy wykresach |
| 10–11 | Korekta językowa i merytoryczna, formatowanie zgodnie z wymogami uczelni, bibliografia, abstrakty. Iteracje z promotorem. | Wersja gotowa do złożenia. | Samodzielnie + asysta AI przy redakcji |
| 12–13 | Bufor: opóźnienia, dodatkowe poprawki po recenzji promotora, przygotowanie obrony. | Praca złożona. Prezentacja obrony gotowa. | Samodzielnie |

### 6.2. Założenia harmonogramu

- Tryb pracy: 15–20 godzin tygodniowo. Przy pełnym etacie harmonogram skraca się do ok. 6–8 tygodni; przy 5–10 h/tyg wydłuża się do ok. 5–6 miesięcy.
- Faza implementacyjna (tyg. 1–4) kończy się testami jednostkowymi dla każdego z trzech backendów. Bez przejścia tego "checkpointu" nie zaczynamy eksperymentów.
- Asysta AI w tygodniach 1–4 skraca fazę implementacji z ok. 8 tygodni do 4. Główne oszczędności: szkielet projektu, kod backendów pamięci, testy jednostkowe, harness ewaluacyjny.
- Pisanie pracy uruchomione w tygodniu 4 — równolegle z eksperymentami, nie na końcu. To jeden z największych czynników skracających czas całego projektu.
- Tygodnie 12–13 jako bufor są świadomym założeniem, nie luksusem. Eksperymenty z LLM zwykle generują niespodzianki wymagające dodatkowych iteracji.

### 6.3. Główne ryzyka czasowe

- Graphiti / ekstrakcja encji wymaga więcej strojenia niż założono — bufor: dodatkowy tydzień w fazie implementacji lub fallback na mem0. Test jednostkowy backendu Graph wykryje problem wcześnie.
- Rate limity darmowego tieru Gemini wydłużają pełen run z minut do godzin — mityguje to cache LLM (re-run jest darmowy), rozłożenie eksperymentów na kilka dni i exponential backoff.
- Pierwsze wyniki okażą się podejrzane (artefakt promptu lub retrievera) i będą wymagały re-runu — mityguje to cache LLM i krótka pętla iteracji.
- Cykl recenzji z promotorem dłuższy niż założony — bufor w tygodniach 12–13.

### 6.4. Rola asysty AI w pracy magisterskiej

Zgodnie z dobrą praktyką akademicką, w sekcji metodologii pracy zostanie wprost wskazane, w jakich obszarach wykorzystano asystę AI. Konkretnie: generowanie kodu narzędzia badawczego, refaktoryzacja, testy jednostkowe oraz redakcja językowa fragmentów tekstu. Wartość naukowa pracy — pytanie badawcze, projekt eksperymentu, wybór scenariuszy, interpretacja wyników, dyskusja i wnioski — pozostaje samodzielnym wkładem autorki.

---

## 7. Budżet

Stos został zaprojektowany tak, by całość projektu można było zrealizować bezkosztowo lub z minimalnym budżetem awaryjnym.

- **LLM (Gemini 2.5 Pro)** — Google AI Studio free tier (typowo ok. 1500 zapytań / dzień dla Pro). Przy 810 zapytań ewaluacyjnych w pełnym przebiegu, eksperymenty mieszczą się z dużym zapasem.
- **Embeddingi (text-embedding-004)** — w tym samym darmowym tierze.
- **ChromaDB, Neo4j, Graphiti, Docker, Python, biblioteki** — open-source, $0.
- **Bufor awaryjny**: ok. 30–50 USD na wypadek przekroczenia darmowego tieru (np. szybkie iteracje przy debugowaniu) — w razie potrzeby paid tier Google AI Studio uruchamiany po przekroczeniu progu.
- **Kontrola kosztów**: budget alerts w Google Cloud Console, logowanie usage z każdego wywołania API, twardy próg miesięczny.

---

## 8. Podsumowanie

Projekt sprowadza się do zbudowania jednego, kontrolowanego środowiska eksperymentalnego, w którym jedyną zmienną jest typ pamięci długoterminowej agenta. Plan dzieli się świadomie na fazę implementacyjną (zbudować i zwalidować trzy backendy testami jednostkowymi) i fazę ewaluacyjną (uruchomić eksperymenty i wyciągnąć wnioski). Cała wartość pracy magisterskiej leży w warstwie metodologicznej i analitycznej — nie w skomplikowaniu kodu. Wybór Gemini 2.5 Pro przez Google AI Studio pozwala dodatkowo zrealizować projekt praktycznie bezkosztowo.
