# Audit visivo, dicembre 2026

Data: 21 dicembre 2026. Baseline: `master` @ `82263b4`. Documento di sola analisi: **nessuna modifica al sito**.

Metodo: build di produzione in locale e screenshot con Chromium a 1440 e 390 px, in tema chiaro e scuro, di home, research, publications, repositories, teaching, thesis, laboratory e cv. jQuery e mdb.css, che in produzione vengono da jsdelivr, sono stati serviti dagli stessi pacchetti npm, quindi la resa corrisponde a quella reale. Le misure (contrasto, overflow, peso delle pagine) vengono da script Playwright sulla build.

Questo audit aggiorna `docs/site-audit.md` (4 novembre) e non lo ripete. Da allora sono stati fatti: card Open Graph, font self-hosted, favicon personale, footer, sei figure di dati generate dai codici di ricerca, la striscia "Results at a glance" e il refresh automatico delle figure. La pagina Research è già il pezzo forte: per un pubblico tecnico vale più di qualsiasi ritocco grafico.

## Giudizio sintetico

Le basi visive sono buone. Rimangono tre ordini di problemi:

1. **Difetti verificabili** da correggere (contrasto in dark mode, tabella del CV su mobile, file del template pubblicati).
2. **Residui del tema al-folio** nelle pubblicazioni, che stonano con il resto del sito.
3. **La scienza si vede nelle figure ma non nel testo.** Il sito non ha nemmeno un'equazione renderizzata, e pubblicazioni, codice e dati non sono collegati tra loro.

---

## A. Difetti da correggere (verificati)

| # | Problema | Evidenza | Proposta | Effort |
|---|---|---|---|---|
| A1 | **Pulsanti illeggibili in dark mode.** Su Research ("Research areas") e Laboratory ("Testing systems") il pulsante principale ha testo bianco su `#8bbce9`. | Contrasto ≈ 2,0:1 (WCAG AA richiede 4,5:1). In home lo stesso pulsante usa già il testo scuro `#0b2339`, che va bene. | Usare in `html[data-theme='dark']` lo stesso colore del testo della home per tutti i pulsanti primari. Aggiungere a `check_browser.py` un controllo di contrasto sui pulsanti. | S |
| A2 | **Tabella del CV tagliata su mobile.** A 390 px la tabella `table-cv` scorre in orizzontale (339 px di contenuto in 311 px). "Researcher in machine design" e l'URL risultano tagliati. | Misura `scrollWidth > clientWidth`; screenshot `cv-390`. | Sotto 576 px, etichetta sopra e valore sotto, con `overflow-wrap: anywhere` sugli URL. | S |
| A3 | **File del template pubblicati.** In `_site/assets/img` finiscono `al-folio-preview`, `code-`, `distill-`, `math-`, `photos-`, `projects-` e `publications-screenshot`, ciascuno con tre varianti WebP. C'è anche `prof_pic.jpg` originale da 2,2 MB. | `ls _site/assets/img`. | Rimuovere gli screenshot del tema (li usa solo il README originale di al-folio) ed escludere `prof_pic.jpg` dal deploy, tenendo solo le varianti WebP. | S |
| A4 | **PDF editoriali pubblicati (aperto da novembre, M6).** 22 PDF in `assets/pdf` (88 MB), di cui molti nella versione dell'editore (`1-s2.0-…-main.pdf`, Elsevier). | `ls _site/assets/pdf`. | Serve una decisione tua per ogni PDF: tenerlo se è OA o accepted manuscript, altrimenti linkare il record IRIS/ARPI. Rischio legale più basso e sito più leggero. | M |

## B. Coerenza visiva

| # | Problema | Proposta | Effort |
|---|---|---|---|
| B1 | **Le pubblicazioni hanno ancora l'aspetto di al-folio**: pulsanti `DOI` e `PUBLISHER` maiuscoli in riquadro e `BibTeX` con bordo sinistro (in home e in Publications). Il bordo sinistro colorato e le scatole sono tra i pattern che hai escluso. | Link testuali in minuscolo come nel resto del sito ("DOI", "Publisher", "Cite", "PDF") e BibTeX in un `<details>` senza bordo. | S |
| B2 | **"Recent Publications" in home** è l'unico titolo blu e in Title Case. Gli altri titoli sono neri e in sentence case ("Software and research data"). | "Recent publications", colore del testo. | S |
| B3 | **Larghezze diverse (aperto, M1).** In home l'elenco delle pubblicazioni è largo 800 px dentro una griglia da circa 1130 px: a destra resta un vuoto. Lo stesso succede su Publications, Repositories e CV rispetto a Research. | Una sola colonna di testo (circa 70 caratteri) allineata alla griglia larga, con le figure su tutta la larghezza. | M |
| B4 | **Etichette in maiuscoletto dentro le figure**: `FATIGUE RESEARCH`, `Σ / T`, `RESEARCH AREAS` nell'hero, `CRITICAL PLANE EXPLORER` e simili sopra le figure di Research. Sono di fatto eyebrow label, che CLAUDE.md esclude per il testo della pagina. Dentro le figure funzionano come etichette da strumento. | Scelta tua: tenerle solo come titolo tecnico della figura, oppure toglierle e lasciare il titolo in serif sotto. Le etichette dell'hero che non dicono nulla (`Σ / T`, `RESEARCH AREAS`) si possono togliere in ogni caso. | S |

## C. Cosa manca per un pubblico accademico e "nerd"

In ordine di rapporto tra impatto ed effort.

| # | Idea | Dettaglio | Effort |
|---|---|---|---|
| C1 | **Equazioni nelle figure** | Il sito ha zero formule renderizzate (verificato su tutte le pagine). Le figure hanno già un pannello "How it is computed": è il posto naturale per 1–2 formule ciascuna, con KaTeX renderizzato **al build** (nessun JS nel browser, nessun flash). Ad esempio, Findley: $\max_{\mathbf n}\left(\tau_a(\mathbf n) + k\,\sigma_{n,\max}(\mathbf n)\right)$; Rosenthal: $\tilde U$, $\tilde P$ con la definizione del paper. Le formule si scrivono a mano dal paper sorgente e vanno riviste da te. | M |
| C2 | **Figure citabili e riproducibili** | Sotto ogni figura: "Download data" (il JSON c'è già, si può aggiungere un CSV), "Cite this figure" (repository@commit e DOI del paper) e un link che riapre la figura nello stato scelto (`#fig=seancp&case=torsion90`). Il materiale c'è già tutto in `figure_sources.yml` e nei JSON. | S–M |
| C3 | **Pagine per pubblicazione con meta `citation_*`** | Oggi la build ha 0 meta `citation_*`: Google Scholar non indicizza il sito come fonte. Una pagina per paper con abstract (16 voci lo hanno già nel `.bib`), DOI, figura, link a codice e dati, e `citation_title`, `citation_author`, `citation_doi`, `citation_pdf_url` (solo per i PDF OA, vedi A4). | M |
| C4 | **Collegare paper, codice e dati** | 14 output del catalogo hanno `related_publications`, ma nessuna voce del `.bib` ha `code` o `data`: il collegamento esiste da un lato solo. Generare i pulsanti "Code" e "Data" della pubblicazione dal catalogo, senza duplicare i dati. | S |
| C5 | **Technical notes (aperto, M4)** | Le tre note ritirate (forma chiusa del piano critico, metodo semi-analitico, ECP) sono il contenuto più tecnico che il sito abbia avuto. Con C1 e le figure esistenti diventano pagine da "quaderno". Serve la tua revisione dei testi. | M per nota |
| C6 | **Talks e timeline** | Pagina con seminari e congressi (ICMFF, FABER, ESIS) da `_data/academic_service.json`, più una timeline 2017→2026 da dati già presenti (visite estere, progetti, release software). | M |
| C7 | **Ricerca globale `Ctrl-K`** | Indice JSON statico di pubblicazioni, output, corsi e tesi generato al build. Un tocco da sviluppatore, utile con 30 paper e 16 output. | M |

## D. Tre direzioni possibili

1. **Rifinitura (consigliata come primo passo).** A1–A3, B1–B2 e C2, C4. Nessun cambio di stile, una o due PR, effetto subito visibile in dark mode e su mobile.
2. **"Living paper".** C1, C3, C4, poi C5. Ogni paper diventa un nodo che collega testo, equazione, figura, codice@commit e dati. È la direzione più forte per un pubblico accademico, e la più utile per Scholar.
3. **"Textbook interattivo" per la didattica.** Curva S-N con banda di dispersione, diagramma di Haigh e cerchi di Mohr per Teaching e Thesis, generati da `multifat` dove possibile, come le figure di Research. Utile per gli studenti, meno per la visibilità scientifica.

Consiglio: 1 subito, poi 2. A4 richiede comunque una tua decisione sui PDF.

## Decisioni che servono da te

- A4: quali PDF tenere.
- B4: etichette in maiuscoletto nelle figure, sì o no.
- C1 e C5: rilettura delle formule e delle note prima della pubblicazione.
