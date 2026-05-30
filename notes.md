appunti generali:
L&#39;uso di un ROV (Remotely Operated Vehicle) multicamera per il rilievo 3D subacqueo rappresenta
l&#39;avanguardia della fotogrammetria marina, permettendo di ricostruire modelli digitali precisi di infrastrutture,
relitti o fondali senza l&#39;impiego di subacquei. 

Modelli di ROV per Rilievo 3D
I sistemi multicamera ottimizzano la raccolta dati catturando simultaneamente più angolazioni, riducendo i
tempi di missione e migliorando la sovrapposizione delle immagini per il software di ricostruzione. 
Blue Atlas Robotics (Blue Atlas ROV): Specificamente progettato per il rilievo 3D, utilizza 8 telecamere ad
alta risoluzione posizionate strategicamente per catturare ogni dettaglio e generare modelli 3D accurati di
asset sommersi.
Boxfish Research (Alpha e Luna): ROV di classe professionale che possono integrare sistemi multicamera e
sensori avanzati. Il modello Luna supporta video fino a 8K e foto da 50MP, ideali per fotogrammetria di
altissima qualità fino a 1.000 metri.
Deep Trekker (Serie Revolution e Pivot): Questi ROV sono ampiamente utilizzati per missioni di
fotogrammetria grazie alla loro stabilità e alla capacità di integrare sensori esterni e telecamere ausiliarie per
modelli 3D dettagliati.
Chasing M2 Pro / Pro Max: Un&#39;opzione più accessibile per utenti professionali, dotata di 8 propulsori per
movimenti omnidirezionali precisi. Supporta l&#39;integrazione di telecamere esterne (come GoPro) e sistemi di
posizionamento subacqueo USBL per georeferenziare i rilievi. 
Tecnologie e Metodologia
Per ottenere un rilievo 3D efficace, il ROV deve combinare diverse tecnologie:
Fotogrammetria: Processo di &quot;stitching&quot; di immagini 2D sovrapposte (solitamente tramite software
come Agisoft Metashape) per creare nuvole di punti e modelli mesh 3D.
Sistemi Stereo-Vision: L&#39;uso di coppie di telecamere (stereo) permette di calcolare la profondità e scalare
correttamente il modello 3D, garantendo misure metriche accurate.
Integrazione Sonar Multibeam: In acque torbide, dove la visibilità è scarsa, i ROV possono montare sonar
multibeam (come il BlueView BV5000) per ottenere scansioni 3D acustiche ad alta risoluzione.
Luci a LED ad alta potenza: Essenziali per compensare la perdita di colore e luminosità in profondità,
assicurando che le immagini abbiano il contrasto necessario per gli algoritmi di allineamento. 
Considerazioni sui Prezzi
I costi variano significativamente in base alla classe del veicolo:
Consumer/Prosumer (es. Chasing Dory, Fifish V6): Da circa 350 € a 2.000 €. Adatti per ispezioni visive
semplici o fotogrammetria di base in acque basse.
Professionali/Observer (es. Deep Trekker DTG3, Chasing M2 Pro): A partire da circa 13.900 € per
configurazioni base, salendo rapidamente con l&#39;aggiunta di sensori di posizionamento e multicamere. 

LA FOTOGRAMMETRIA GPS ASSISTITA - ASV
La fotogrammetria assistita da GPS (GPS-Aided Photogrammetry) è un sistema di rilievo geospaziale che
utilizza dati GNSS (GPS, GLONASS, Galileo) ad alta precisione, spesso in modalità RTK (Real-Time
Kinematic) o PPK (Post-Processed Kinematic), per georeferenziare direttamente le immagini acquisite da
droni o velivoli. Questo metodo riduce o elimina la necessità di posizionare punti di controllo a terra (GCP),
velocizzando le operazioni di campagna e migliorando l&#39;accuratezza metrica dei modelli 3D e delle mappe
ortofotografiche generate. 
Componenti e Funzionamento
GNSS/INS (Sistema di Navigazione Inerziale): Registra posizione (X,Y,Z) e orientamento (rollio, beccheggio,
imbardata) della fotocamera nel momento esatto dello scatto.

Direct Georeferencing: Il software elabora le foto abbinandole alle coordinate GPS precise, posizionando
direttamente il modello in un sistema di riferimento cartografico (es. UTM).
SfM-MVS (Structure-from-Motion-Multi-View-Stereo): Algoritmi che creano modelli 3D da immagini 2D
sovrapposte. 
Vantaggi Principali
Minore tempo in campo: Non è necessario rilevare numerosi GCP a terra, operazione lunga e talvolta
pericolosa.
Alta precisione: L&#39;integrazione con sistemi inerziali (IMU) gestisce gli errori di deriva del GPS, garantendo
un&#39;elevata qualità dei dati.
Efficienza in aree complesse: Ideale per zone estese, inaccessibili o con caratteristiche ripetitive dove la
fotogrammetria tradizionale fatica. 
Applicazioni Tipiche
Rilievi fotogrammetrici da droni (UAV) per mappatura.
Monitoraggio ambientale e post-disastro.
Misurazione della distribuzione granulometrica in ambito minerario. 
Software e Strumenti
Soluzioni come Inertial Labs GNSS-Aided INS o piattaforme di pianificazione volo come UgCS vengono
utilizzate per gestire l&#39;acquisizione e l&#39;elaborazione dei dati.

PROPOSTA DI TRASFORMAZIONE LOW-COST DEL ROV CHASING GLADIUS MINI S
1. Parere Critico: I Limiti del Gladius
Stabilità e Payload: il Gladius è leggero. Se aggiungi troppo peso (telecamere, batterie, staffe), sbilanci il
baricentro, i motori sforzano e l&#39;autonomia crolla.
Comunicazione Dati: non si riesce a far passare il segnale video di 4-6 telecamere attraverso il cavo (tether)
originale del Gladius. Si deve registrare a bordo e processare dopo (&quot;Off-line&quot;).
Precisione del Movimento: Per un rilievo 3D serio, serve un controllo della posizione millimetrico che il
Gladius non ha (tende a &quot;scarrocciare&quot;).
2. Soluzioni a Basso Costo (Hardware)
Per la tesi, l&#39;obiettivo non è costruire un robot perfetto, ma dimostrare un metodo.
Multicamera &quot;Poor Man&#39;s Edition&quot;:
Invece di sensori industriali, usare Action Cam come Insta360 Ace Pro2 8K.
Configurazione: montare due Cam lateralmente (per la visione stereo) e una rivolta verso il basso (nadirale).
Il Rig (Staffa): usare una stampante 3D per creare un supporto che si agganci ai punti di fissaggio del
Gladius (quelli per il braccio robotico o le luci). Deve essere idrodinamico.
Sincronizzazione (Il trucco del Flash): dato che le camere non sono collegate tra loro, sincronizzale all&#39;inizio
del video facendo scattare un flash subacqueo o accendendo/spegnendo rapidamente le luci del ROV.
Questo darà il &quot;tempo zero&quot; per allineare i frame in post-produzione.
3. Soluzioni Lato Informatica (Il cuore della tesi)
Qui è dove dai valore alla tesi senza spendere migliaia di euro:
Sfida Informatica: &quot;sfocatura e colore” —&gt; sviluppare un algoritmo dedicato (in Python/OpenCV) per
il Dehazing (rimozione della nebbia d&#39;acqua) e la correzione del colore automatica prima di dare i dati al
software 3D.
Structure from Motion (SfM): usare software Open Source come Colmap, Meshroom o RealityScan. Sono
gratuiti e permettono di sperimentare con i parametri di ricostruzione molto più dei software commerciali.
Integrazione Biologica: creare uno script che, una volta generato il modello 3D, calcoli automaticamente
la superficie (area) coperta da una determinata specie (es. coralligeno o prateria di Posidonia). Questo
unirebbe perfettamente informatica e biologia.
La fotogrammetria stereo è fondamentale per studi scientifici con ROV: il vantaggio enorme per un lavoro
fotogrammetrico è che, conoscendo la distanza tra le lenti (chiamata baseline), si può calcolare le
dimensioni reali (centimetri, non solo proporzioni) di ciò che viene inquadrato dalle camere con estrema
precisione.
Ecco come realizzarla con il tuo Gladius Mini S a basso costo:
1. Il Setup Hardware (Low Cost)
Servono due Action Cam identiche.
Montaggio: fissare le due camere su una barra rigida montata sotto il Gladius.
Orientamento: devono essere perfettamente parallele (stereo puro) o leggermente convergenti.
Baseline: una distanza di 10-15 cm tra le lenti è ideale per rilievi a una distanza di 1-2 metri dal
fondale/target.
2. Il Flusso di Lavoro (La parte Informatica)
Per la tesi, il lavoro si divide in tre fasi software:
A. Calibrazione (Fondamentale): le lenti subacquee soffrono di distorsioni dovute all&#39;indice di rifrazione
dell’acqua. Cosa fare: riprendere una scacchiera (checkerboard) plastificata sott&#39;acqua da varie angolazioni.
Software: usare la libreria OpenCV (Python) e la funzione cv2.stereoCalibrate. Questo ti darà le &quot;matrici
intrinseche ed estrinseche&quot;, ovvero la carta d&#39;identità geometrica del tuo sistema.
B. Sincronizzazione dei Frame: poiché le camere sono indipendenti, i video non inizieranno mai nello stesso
istante. Soluzione informatica: scrivere uno script Python che cerchi un evento visivo istantaneo (un flash o
un colpo secco visibile nel video) per allineare i frame dei due flussi video al millisecondo.

C. Disparity Map (Mappa di Disparità): il cuore del rilievo 3D. Lo script confronta il pixel (x,y) della camera
sinistra con lo stesso pixel nella camera destra. La differenza di posizione (disparità) indica la profondità.
Strumento: StereoSGBM (Semi-Global Block Matching) in OpenCV. Trasforma i due video in una &quot;nuvola di
punti&quot; (point cloud) 3D georeferenziata rispetto al ROV.
3. Applicazione in Biologia Marina: qui la tesi diventa brillante. Con la fotogrammetria stereo puoi: Misurare
la Taglia: Misurare la lunghezza di un pesce o il diametro di una gorgonia senza toccarli e senza posizionare
righelli fisici (che spaventano la fauna). Calcolo Volumetrico: Stimare il volume di una colonia corallina o di
una roccia, dato utile per calcolare la biomassa. Monitoraggio Temporale: Se torni nello stesso punto dopo
mesi, puoi confrontare i modelli 3D e vedere quanto è cresciuta la specie studiata in millimetri.
FOTOGRAMMETRIA DEL LIMITE SUPERIORE DELLE PRATERIE DI POSIDONIA E DEI BANCHI AD
OSTRICHE DEL PROGETTO LIFE
- Agganciare il ROV ad una boa che lo aiuti a restare sospeso mentre avanza con i motori e porta il rig di
action cam nadirali - sulla boa, che resterà sempre coassiale al ROV potrà essere montato un GPS o un
smartwatch che generi il .gpx del percorso del ROV.
Georeferenziazione precisa: il segnale GPS non penetra l&#39;acqua. Agganciando uno smartphone o uno
smartwatch sulla boa (esattamente sulla verticale del ROV), si riesce ad ottenere una traccia .gpx che puoi
sincronizzare con i timestamp delle Action Cam. Ogni foto avrà coordinate lat/long quasi perfette. —&gt;
CONDIZIONI DI METEO E MARE CALMO
Controllo della quota (Nadirale): se il cavo tra boa e ROV è corto e teso, la boa funge anche da &quot;limitatore di
profondità&quot;. Questo aiuta a mantenere le camere nadirali (rivolte verso il basso) a una distanza costante dal
fondo, fondamentale per avere una risoluzione uniforme nei modelli 3D.
Stabilità del Gladius: il Gladius Mini S è leggero e soffre le correnti. La boa &quot;ancora&quot; il ROV alla superficie,
riducendo le oscillazioni brusche e migliorando la qualità del frame per la fotogrammetria.
Criticità da gestire
L&#39;effetto &quot;Pendolo&quot;: se si naviga troppo velocemente, il ROV non sarà più esattamente sotto la boa ma
rimarrà indietro a causa dell&#39;attrito del cavo.
Soluzione: procedere a velocità costante e molto bassa (0.5 nodi). In fase informatica, potrai applicare un
&quot;offset&quot; temporale o spaziale se necessario. Il cavo (Tether): assicurarsi che il cavo che collega il ROV alla
boa non sia il cavo dati delicato, ma una sagola di nylon resistente che sopporti la trazione, a cui fisserai il
tether con dei piccoli elastici o velcro.
Visibilità della Posidonia: il limite superiore è spesso in acque basse (3-10m). Con molta luce, il riflesso del
sole sulla superficie può creare &quot;macchie&quot; bianche sul fondo.
Consiglio: effettuare i rilievi nelle ore centrali (sole allo zenit) o con cielo leggermente velato per minimizzare
le ombre dure.
Suggerimenti per la parte Informatica (Tesi)
Per rendere la tesi di alto livello, si può implementare questo workflow:
Interpolazione GPX: scrivere uno script Python che legga il file .gpx e, tramite il timestamp delle foto,
assegni a ogni scatto la coordinata GPS corretta.
Mapping della Posidonia: usare la nuvola di punti 3D per distinguere tra &quot;sabbia&quot; e &quot;posidonia&quot; in base
all&#39;altezza dal fondo (la Posidonia crea un &quot;cuscino&quot; rilevabile dal software di fotogrammetria).
Analisi della Densità: provare a contare il numero di fasci per mq direttamente dal modello 3D scalato grazie
al rig stereo.
Consiglio Hardware Low-Cost
Invece di uno smartwatch, usare uno smartphone vecchio dentro una custodia stagna sulla boa. Esistono
app come GPS Logger che esportano dati ad alta frequenza (1 posizione al secondo o più), molto più precisi
di un orologio commerciale per questo scopo.

4. Strategia per una Tesi Vincente
Puntare sulla validazione scientifica:
L&#39;Esperimento: fare un rilievo di un oggetto di dimensioni note (un cubo di cemento o una griglia di
calibrazione) a diverse profondità o condizioni di torbidità.
Analisi dell&#39;Errore: comparare il modello 3D ottenuto dal Gladius &quot;modificato&quot; con misure reali prese a mano
o con un sensore laser.
Software Bridge: scrivere un piccolo software per estrarre i metadati di navigazione dal log del Gladius
(RICHIEDENDO SDK log file all’azienda per motivazioni di ricerca) e prova a &quot;iniettarli&quot; nei metadati delle
foto delle Action Cam per aiutare l&#39;allineamento 3D.
Consiglio pratico: concentrarsi sulla fotogrammetria stereo. Anche solo aggiungendo una seconda camera
parallela a quella principale, o meglio ancora lavorare su due coppie stereo, e scrivere il codice per calcolare
la distanza degli organismi marini (es. misurare il diametro di una conchiglia senza toccarla), si avrebbe una
tesi eccellente e a costo quasi zero.

DISSEMINAZIONE E INNOVAZIONE DEL DATO SCIENTIFICO DEL RILIEVO
Gaussian Splatting in 3DVista VR pro —&gt;

https://www.thefuture3d.com/blog/state-of-gaussian-splatting-2026/

---
prima versione:
"Titolo del Progetto
Sviluppo di un Sistema Integrato ROV-Boa per Rilievi Fotogrammetrici 3D e Monitoraggio
Bionomico Avanzato di Habitat Marini Protetti (Nature-Based Solutions).
2. Introduzione
L’applicazione della fotogrammetria marina sta diventando sempre più un'esigenza
prioritaria per la ricerca in biologia marina (indagini bionomiche e cartografia tematica) e in
archeologia subacquea (gestione del patrimonio sommerso), consentendo mappature
speditive e non invasive di ecosistemi vulnerabili per di ampi tratti del fondale, con la
possibilità di ottenere Modelli Digitali. Il progetto si inserisce nei framework operativi dei
programmi LIFE NatuReef (barriere coralline temperate ad ostriche) e Interreg
Biopressadria (Posidonia oceanica), focalizzati sulle NBS (Nature-Based Solutions). Sotto
la supervisione di Simone Modugno (Tutor del tirocinio e possibile Correlatore in qualità di
Cultore della Materia presso DISAP UniFE), lo studente DANILO POLI potrà, così,
acquisire competenze trasversali nell'acquisizione e processamento di Big Data subacquei
presso l'Università di Ferrara.
3. Materiali e Metodi
Vettore e Stabilizzazione: impiego del ROV Chasing Gladius Mini S. Per superare i limiti di
stabilità e georeferenziazione, il ROV sarà vincolato a una boa di superficie tramite sagola
di nylon/acciaio (regolabile in lunghezza e nel futuro accoppiata ad un verricello elettrico
comandato da remoto). La boa fungerà contemporaneamente da stabilizzatore
idrodinamico (a compensazione dell’eventuale esubero del payload del ROV) e da
limitatore di profondità, garantendo una quota nadirale costante dal fondale per una
risoluzione uniforme per il DTM. Questa strategia consentirà anche, in condizioni di mare
calmo e onda limitata, di poter avere una coerenza (il cui errore dovrà essere tenuto in
conto e calcolato via software) tra il posizionamento subacqueo del ROV e il
posizionamento satellitare in superficie (traccia .GPX), andando così a georeferenziare via
software tutte le immagini rilevate dalle camere.
Sensing e GPS: sulla boa verrà alloggiato uno smartphone/sistema con app &quot;GPS Logger&quot;
per acquisire tracce .gpx ad alta frequenza (1Hz+), mantenendo la verticale coassiale sul
ROV. Parallelamente, un computer subacqueo montato sul ROV registrerà dati di
temperatura, tempo e profilo batimetrico, associati al Timestamp.
Sistema Ottico: configurazione multi-camera con tre Insta360 Ace Pro 2 8k (dotate di
Timestamp interno e programmate per acquisizioni sequenziali di immagini UHD ogni 1
sec): a) 2 camere opereranno in stereo-visione nadirale (coppia stereoscopica) con
distanza baseline nota per le successive misure metriche di precisione e la scalabilità del
sistema; b) 1 camera sarà disposta frontalmente, angolata a 45° tilt down e accoppiata alle
immagini della camera principale del ROV (ulteriore coppia stereoscopica frontale dotata
di luci 2x 6000 lumen).
Sviluppo Software: si richiederà la disponibilità dello sblocco dell'SDK a CHASING per
poter estrarre i dati di navigazione del ROV (oscilloscopio, profondimetro, bussola,
inclinometro, potenza motori, ecc). In subordine, lo studente DANILO POLI potrebbe
sviluppare un software in Python (OpenCV) per il &quot;Data Fusion&quot;: accoppiamento e
correzione delle tracce gpx con i dati batimetrici e le immagini delle 4 camere (3 Insta + 1
ROV) basato sulla calibrazione dei timestamp iniziali. —&gt; DASHBOARD di navigazione da
remoto asincrona (non real time).
4. Risultati Attesi
Creazione di Digital Twin ad alta risoluzione (tramite SfM e Gaussian Splatting) per l'analisi
della biomassa e del diametro degli organismi marini (metodo assolutamente non
distruttivo).
5. Prospettive Future
Sviluppo di un plugin dedicato per automatizzare il collegamento tra i prodotti
fotogrammetrici (Agisoft Metashape, Reality Scan) e QGis, facilitando la produzione
immediata di DTM e carte bionomiche vettoriali."

---
ultima versione:
"TIROCINIO E TESI DA VALUTARE

Titolo del progetto: Sviluppo di un sistema integrato ROV-Boa low-cost per rilievi speditivi fotogrammetrici e monitoraggio bionomico degli ambienti marini di interesse scientifico
Obiettivi formativi:
Acquisizione di competenze trasversali nel processamento di Big Data subacquei e nella creazione di Digital Twin ad alta risoluzione.
Apprendimento di tecniche di fotogrammetria marina non invasiva per la tutela di ecosistemi vulnerabili.
Attività e Contenuti:

Integrazione hardware: stabilizzazione e tracciamento di un ROV modello Chasing Gladius Mini S tramite boa di superficie per georeferenziazione satellitare (.GPX).

Sviluppo software: programmazione in Python (OpenCV) per il "data fusion" (accoppiamento tracce GPS, dati batimetrici e immagini multi-camera, ecc).

Analisi dati: utilizzo di algoritmi SfM e Gaussian Splatting per l'analisi della biomassa marina e per la produzione di DTM e carte bionomiche e batimetriche.

Automazione GIS: sviluppo di plugin per collegare software fotogrammetrici (Agisoft Metashape / MeshRoom / Reality Scan, ecc) a QGis per la produzione di carte bionomiche/batimetriche."

---
user manual:
ROV
1. SD card slot
2. LED light
3. Camera
4. Thruster
5. Drain hole/Exhaust hole
6. Tether cable socket/charging port
7. Accessory installation area
8. Peripheral port ( Note: When an external device is not connected,
screw in the plug before allowing contact with water.)
The GLADIUS MINI S is an underwater drone designed for underwater photography, scientific exploration, and safety inspection. Compared with the previous
generation GLADIUS MINI, the MINI S supports the mounting of grabber claws, sports cameras, etc. Battery capacity is upgraded and the battery life is
increased by 70%. With CHASING's patented motor technology, the chance of sand jamming can be effectively reduced. The ROV has a built-in 4K/12 million
pixel EIS camera, 1200 × 2 lumens LED lights, and a 64G pluggable Micro SD memory card. A professional wired direct-connect remote controller ensures stable
operation and a continuous connection. The aluminum alloy compact fuselage (weight less than 3kg) and optional E-Reel allow one person to quickly deploy the
drone in 3 minutes. It is a lightweight, easy-to-use, and reliable underwater drone.
EN EN
Disclaimer
Any user, before using the GLADIUS MINI S underwater drone, must read this statement carefully.
Once this product is used, it shall be deemed that the user has recognized and accepted the entirety of this
statement.
When using this product, if personal injury or property damage (including direct or indirect loss) occurs due to the following reasons,
CHASING will not be liable for compensation:
1. Damage caused by an operator in poor physical or mental condition when using the machine.
2. The operator's subjective intention to deliberately cause personal injury, property damage, etc.
3. Compensation for any further related damage caused by an accident.
4. The product is not properly assembled or operated according to the guidance in this manual.
5. Other damages caused by self-modification or replacement using non-CHASING accessories or parts, resulting in poor operation of
the entire ROV.
6. Damage caused by using non-CHASING products or imitating CHASING products.
7. Compensation for damage caused by operation error or subjective judgment error.
8. Problems such as natural wear and tear, corrosion, and circuit aging that cause the ROV to operate poorly.
9. The ROV issues a low-battery warning and the operator still does not recall the ROV, causing the ROV to lose contact.
10. Knowing that the ROV is in an abnormal state (such as obvious failure of main components, obvious defects, or missing parts), and
the operator still puts it in water, thereby resulting in damage.
11. Damage caused by the ROV being in sensitive waters such as military management zones and open ocean areas without official
permission.
12. Operating the ROV in adverse water conditions (such as strong winds, large waves, mud and sand).
13. The ROV encounters uncontrollable situations such as intense collisions, tsunamis, or being swallowed by animals.
14. Damage due to any image data obtained by the operator using the ROV that infringes on intellectual property rights.
15. Other damages that are not within the scope of CHASING's responsibility.
03 04

��
��
��
��
��
��
��
� ��
�
�
�
�
�
�
�
�
�
�
�
� �
�
1. Power switch: turn on/off remote controller.
2. Power indicator: green light (high battery level); blue light (medium
battery level); red light (low battery level).
3. Wi-Fi switch button: switch between 2.4G/5G Wi-Fi.
4. Remote controller connection indicator: ROV/2.4G/5G.
5. One-key reset: in any posture, the ROV can be reset to the horizontal
state.
Long press to switch the control mode.
6. Unlock: lock/unlock the motor, the current state of the motor can be
confirmed in the App.
7. Fill light control button: fill light [off/medium brightness/high
brightness] control.
8. Safety buckle: can be used with a safety rope to prevent the remote
controller from falling.
9. Control stick: used to control the navigation of the ROV. Refer to the
navigation posture for specific operations.
10. Grabber claw button: Press and hold to enable/disable grabber claw
function.
11. Video/Photo: short press to take photo/start or end video recording;
long press to switch between photo and video mode.
12. Right scroll wheel: Control opening and closing of the grabber claw.
13. Left scroll wheel: adjust the pitch angle.
14. Type-C port: direct communication between the controller and the
mobile phone/tablet.
15. HDMI port: 1080P high-definition real-time image output.
16. Tether cable socket/charging port.
17. Mobile phone/tablet bracket: used to attach the mobile phone/tablet.
Open both ends to insert the device, then press the button on the back
to tighten the device.
Note: Damage caused by immersion in liquid is not covered by the
warranty. To avoid damage, do not put the remote controller in water.
Remote controller indicator light
Battery: The battery indicator light has three color states. Red: the red light stays on without flashing when the battery level is between 10% and 30%; the red
light flashes when the battery level is between 0% and 10%. Blue: the blue light stays on without flashing when the battery level is between 30% and
70%.
Green: the green light stays on without flashing when the battery level is between 70% and 100%.
2.4G: Wi-Fi indicator light, always on when the 2.4G frequency band is working.
5G: Wi-Fi indicator light, always on when the 5G frequency band is working.
ROV: communication between the remote controller and the ROV (flashing: not connected, steady: connected).
One-key reset button: when the machine is in a non-horizontal state, the blue light under the button is always on.
Unlock button: after unlocking, the blue light under the button is always on.
Fill light button: when the fill light is bright, the blue light under the button is always on. when the fill light is low, the blue light under the button flashes. when the
fill light is turned off, the blue light under the button is off.
100/200m tether cable & winder
The winder is used to store the tether cable, and the tether cable is used to connect the ROV
and the controller.
1. Tether cable socket 2. Winder shell
3. Tether cable 4. Hanging buckle
Note: Do not put the unconnected tether cable socket into the water or allow liquid to
splash into it. Check whether the O-ring on the tether cable socket is missing or damaged.
If so, please replace it before use.
1 Install the CHASING GO1 App
Installation and connection
CHASING GO1 App: (For iOS 9.0/Android 4.4 and above) Scan the QR code
below to download or visit the iOS App Store/Google Play to download.
Remote controller
EN EN
05 06
Note: When users first download and use the App, a pop-up prompt requires
checking “Always Allow” for all options to continue normal App operation and
successful device connection. Checking “Deny” will prevent the App from
connecting to the device, and users need to re-enable the permission.
Allow "CHASING GO1" to access
nearby device information?
Connect to paired Bluetooth devices and
discover Bluetooth devices.
Deny Always Allow
无线局域网
无线局域网
xxxxxxxxxx
加密
选取网络...
中国移动 20：37 89%
设置
chasing_xxxxx
加密
xxxxxxxxxx
加密
xxxxxxxxxx
加密
Chasing_xxxxx
5
6
4
2
3
After opening the App, tap the "Enter Camera" button.
Once you enter the camera, you will see the CHASING GO1
App's real-time image transmission.
Connect the remote controller and mobile phone/tablet
Launch ROV
1. When the ROV is not connected to an external device, the 4-pin connector plug must be
screwed on to prevent damage to the ROV.
2. When launching the ROV, hold the grips on both sides of the machine with both hands and
gently toss it into the water. After unlocking the motor, you can start diving operations. For the
best experience, it is recommended to ensure that the water depth exceeds 1 meter before
starting.
Connect the ROV and remote controller
Note: Check whether the O-ring on the tether cable socket
is missing or damaged. If so, replace it before use.
Turn on ROV
Note: Unlock the machine only once everything is ready and after the machine is placed in water.
Note: As the App is frequently updated, such update
information is not introduced in the paper version of the
user manual. For the relevant operations of the App and
the machine, refer to the App startup interface —> the
icon in the upper right corner —> Help —> Tutorial/FAQ,
or directly send an email to consult our global technical
support: support@chasing-innovation.com
Video and Picture Download
Insert the two ends of the tether cable into the ROV and remote controller and tighten the fastening nuts.
Turn on the power switch (ON/OFF) of the remote controller. The battery indicator 2.4G or 5G indicator
light and the ROV indicator light will turn on without flashing. At the same time, the LED auxiliary light
on the ROV will light up briefly, accompanied by two self-test sounds.
1) Refer to step 4 to connect the remote controller and mobile phone/tablet.
2) Tap on the gallery in the lower right corner of the App's main interface.
3) Find the video/picture you want to download and tap the download button.
Once the download is complete, the video and picture will be directly saved
to the mobile phone/tablet photo album. Videos and pictures are generally
saved in the Download folder on Android devices and directly saved to the
photo album on iPhone devices.
There are two ways to connect the remote controller to the mobile phone/tablet. The recommended
method is to use a cable.
The connection methods are:
Method 1: Remote controller cable connection
Connect the included remote controller cable to the remote controller and the mobile phone/tablet (use
the cable that corresponds to the port on the mobile device), and connect the end with the mobile phone
graphic to the mobile phone/tablet.
Method 2: Wi-Fi connection
Enter the mobile phone/tablet's Wi-Fi connection interface, connect to "CHASING_XXXX", default Wi-Fi
password: 12345678.
Note:
* If your mobile phone/tablet does not successfully connect, try to turn off your mobile phone/tablet's
Wi-Fi first. If you still cannot connect, then try to turn off your mobile phone/tablet's cellular data
connection.
* If none of the above methods produce a successful connection, it may be a mobile phone/tablet
compatibility issue. Try to select method two, "Wi-Fi Connection".
* The remote controller's Type-C port and the included remote controller cable do not support charging.
App Interface Introduction Settings Compass
VR Live Broadcast
Time-lapse
Photography Slow Motion
Back
Menu
Depth Lock
Lock/Unlock
Temperature
Depth
Light Relative Angle
3D Gesture
Signal Strength
Battery Level
Photo/Video
Switch
Photo/Video
Switch
Camera
Settings Menu
EN EN
07 08

Navigation posture
ROV posture ROV posture
Snorkeling Head up/down
Remote controller
Right control stick
Remote controller
Left scroll wheel
Charging Instructions
ROV & remote controller: the 2-in-1 adapter (12.6.V 3A) can charge the ROV and remote controller.
Indicator light: red light indicates normal charging, green light indicates that charging is complete.
1.8kg (100m)
100, 200 meters
Weight
Cable length
Winder
Specifications
Camera
CMOS
Aperture
Focus Range
ISO range
Field of view
Maximum picture resolution
Picture type
Video Resolution
Maximum video stream
Video type
SD card memory
1/2.3 inch
F2.8
0.3m ~ ∞
100-6400
150°
12 Million
JPEG/DNG
4K：3840×2160@25/30fps
1080P：1920×1080@25/30/50/60/100/120fps
Slow Motion 4X: 1920×1080@30fps (120fps)
Slow Motion 8X: 1280×720@30fps (240fps)
60M
MP4
64G
3A/12.6V
3.5h
2h
Charger
ROV charging time
Remote controller charging time
Charger
Note: These share the same charger.
Brightness
Color temperature
CRI
Maximum power
Dimming
2x1200LM
5000K-5500K
85
2 x 10W
Three levels, adjustable
LED Fill Light
Size
Weight
Battery
Battery life
Wireless
HDMI
Mobile phone/Tablet bracket
Wired port type
160 × 155 × 125mm
685g
2500mAh
≥6h (depending on the use environment)
Wi-Fi support
1080P support
Supports up to 10 inches
Lightning, Micro USB, USB Type-C
Remote controller
Three-axis gyroscope/acceleration/compass
< ± 0.25m
+/- 2 ℃
IMU
Depth sensor
Temperature sensor
Sensor
Size
Weight
Battery
Buoyancy
Operating temperature
Maximum depth
Maximum speed
Maximum ascent/descent speed
Maximum anti-flow
Maximum battery life
Number of battery cycles
400 × 226 × 145mm
2.7kg
4800mAh × 2
-10g - 10g
-10 °C - +45 °C
100m
4kn (2m/s)
2kn (1m/s）
4kn (2m/s)
4h
>300 times
ROV
Copy Micro SD Card
1) Turn off the controller power switch and wipe off any water droplets on the ROV fuselage (especially the water droplets on the Micro SD card slot).
2) Unscrew the Micro SD card slot cover in a counterclockwise direction and take out the Micro SD card.
3) Use a computer or other device to read the photos and videos from the Micro SD card.
Left control stick Forward/backward Left control stick Turn left/right
EN EN
09 10
100m
4 5 6
1 2 3
Note: After use, it is necessary to clean the attachments on the surface of the rotor (make sure that
the machine is completely shut down), rinse with clean water, and wipe with a cloth after cleaning.
Maintenance and Precautions
Navigation Safety
Open-sea navigation The water quality is
relatively clear without dense seaweed.
Ensure there is no
strong radio or radar
signal nearby.
Dive no more than 100 meters.
Charging protection
· Please use the official standard charger.
· The red light indicates charging.
· The green light indicates that charging is
complete. The charger should be
unplugged shortly after charging is
complete.
Do not touch
the rotating
motor
propellers.
Do not leave the motor
idling for more than 30
seconds in the air to avoid
overheating
Motor/Propeller Tether cable
· Before use, check whether the port has
water droplets. If so, wipe it with the
special absorbent cloth provided by the
factory before use.
O-ring
· Check whether the O-ring of the tether
cable socket is missing or damaged. If so,
please replace it before use.
· Note: After using in sea water, soak the
fuselage in fresh water for at least 1 hour,
and then turn it on for 10 minutes. After
cleaning, wipe it with a cleaning cloth.
Battery protection
Do not drain the battery. Please charge when the
battery level is less than
25%.
Keep the battery level at
50%-70% when not in
use.
Operating temperature
-10℃ - +45℃
Other
1. Before launching, do not turn on the ROV's auxiliary light to avoid burnout.
2. After each use, check whether the motor propellers have any objects such as seaweed or fishing nets entangled in them. At the same time, use fresh water to
rinse the fuselage, then wipe dry and return it to the packing box.
3. The remote controller cannot be rinsed with water. It needs to be wiped with a cleaning cloth.
4. Do not place heavy objects on the machine to avoid damage to it.
5. Teenagers under the age of 16 should only use this ROV under adult supervision.
6. When not in use, do not put the machine in the sun. Store it in a cool place or in a dedicated box.
7. Chloride or other chemicals may corrode the machine. If the swimming pool contains high chlorine content, do not use the ROV in it.
Support
If you have any questions or technical issues, send an email to support@chasing-innovation.com or contact our E-chat customer service staff on the official
website.
This content is subject to change without prior notice.

---
guide modugno:
"How to obtain real-time status data of ROV?
How to confirm if the required data is included in the
data?
The ROV status data contains
• ROV attitude (Euler angle)
• Location
• Temperature
• Battery
• ROV gyro sensor raw value
Note:
• Location data needs to have valid GPS and USBL data to be effective
• ROV gyroscope sensor raw value is supported when firmware version ≥ 1.12.1, the version
check method is as follows
◦ Chinese interface tutorial , focus on firmware version and docking station version
◦ English interface tutorial , focus on Firmware Version and Docking station
version
• Status data transmission frequency is 10Hz.
How to capture ROV status data through packet capture?
Please install Wireshark . After installation, open the program and select the correct network
interface card to capture packets.
The above image is the data capture interface, and the red box area represents common
operations, such as stopping capture, restarting, etc.
When the captured data is mixed with other data, you can reduce the captured data entries by
adding a filter, as follows
In the above picture
• Zone 1, i.e. filter
• Area 2 is the specific content of a single capture data, that is, ROV status data
How to integrate ROV status data through programming?
Establish a communication link
ROV status data is sent in UDP broadcast mode to port : 8500 , that is, the receiving end
needs to listen on this port.
Define state data
Data structure is as follows
// 状态数据 status of ROV
type Status struct {
Pitch float32 json:"pitch" // [rad] Pitch angle (-
pi..+pi)
Roll float32 json:"roll" // [rad] Roll angle (-
pi..+pi)
Yaw float32 json:"yaw" // [rad] Yaw angle (-
pi..+pi)
Depth float32 json:"depth" // [m]
Lat int32 json:"lat" // [degE7] float64 *
10000000
Lon int32 json:"lon" // [degE7] float64 *
10000000
Temperature float32 json:"temperature" // °C
Batteries []Battery json:"batteries"
IMU Imu json:"imu"
}
// 广播数据包 packet of broadcast
type Packet struct {
Id byte // 0x03 状态数据
Version byte
Reserve1 [2]byte
Len uint32 // payload 长度
T byte // 0x01 ROV 状态数据
Reserve2 [3]byte
Payload []byte // Status JSON 序列化后数据
}
// 电池信息 info of battery
type Battery struct {
1
2
3
4
5
6
7
8
9
10
11
12
13
14
15
16
17
18
19
20
21
22
23
24
25
26
Id uint8 json:"id"
Voltage uint16 json:"volt" // mv
Current int16 json:"current" // 10mA
Remaining uint8 json:"remain" // 0 - 100
}
type Imu struct {
GyroX int16 json:"gx" // 0.1°/s
GyroY int16 json:"gy" // 0.1°/s
GyroZ int16 json:"gz" // 0.1°/s
}
27
28
29
30
31
32
33
34
35
36
37
Among them, Packet encapsulates broadcast data packet, and needs to extract the
Payload from it and deserialize JSON to obtain the actual data after receiving the data.
Note: Unspecified fields do not promise maintenance!
Recommendation
• The packet capture method described earlier can be used to observe the actual data format.
Appendix
Change record
Version
number
Change time Change person Change record
2022-03-03 Xi Zhiping Add Status Data Unit
Description
2022-03-28 Xi Zhiping Add packet capture data
icon
v0.0.1 2025-01-14 Xi Zhiping Adjust format", "How to integrate the functions of Mini
series and M2 series ROV cameras?
How to get real-time video streaming?
Real-time video streaming supports RTSP address pulling, so it can be used directly through
programs or applications that support RTSP video streaming.
RTSP address: rtsp://admin: admin@192.168.1.88: 8554/stream/0/0
How to integrate camera functions through
programming?
Currently, all open camera functions can be directly implemented through HTTP requests,
please refer to the open API documentation
• Chinese documentation
• English document
Support functions such as taking photos, obtaining file lists, and adjusting fill light brightness.
ROV device HTTP API Server listens 192.168.1.88:80 address, after networking with the
device
• GET class requests can be accessed directly in the browser
• Other requests can be tested using the "Debug" button in the API documentation above
◦ Note:
▪ Only tested in Chrome browsers
▪ Debugging requires plugins, please agree to install when prompted to install plugins
How to take photos and download files through
programming?
Photographing can be done directly through POST /v1/capture requests, and
downloading files can be done through GET /v1/medias/{name}/download .
The API for downloading files requires specifying the file name to be downloaded {name} ,
but because the current version of the API does not return the file name when taking pictures,
the implementation method is more cumbersome and requires
• Obtain the file list through /v1/medias and access the temporary storage
• Obtain and compare the differences again after taking a photo to obtain the file name
• Access API to download files
Appendix
⚠️ Attention
Do not use error codes
Since the design of the error code is being adjusted, please avoid using error codes directly
when programming integration. Please temporarily make basic judgments based on whether
the HTTP Code belongs to 2xx .
The system time is automatically synchronized after connecting to the APP
The system time of the ROV device is the APP time that is automatically synchronized after
connecting to the APP, and it is only synchronized once after the device is powered on.
After powering on, when the APP is not connected, the system time is the default time, starting
from 1970 each time. At this time, the default file naming rule for the camera function is random
string.
Change record
Version Change time Change person Change record
v0.0.1 2025.01.15 Xi Zhiping First edition", "How to install custom peripherals on
CHASING M2 Pro Max?

How to determine if peripherals can be installed?
1. Please confirm whether the expected peripheral is a serial port (UART, RS232, RS485, RS422,
etc.) or an Ethernet port. Currently, ROV devices only support these two interfaces. The
differences between different serial buses can be found in the "Common Serial Buses"
section in the appendix below.
2. Please compare the specifications of the peripheral device to confirm whether the power
supply capacity of the interface needs to be met. The power supply capacity description of
each expansion port of the ROV is shown in the table
3. Please check the peripheral specification manual or consult the peripheral supplier. The
peripheral cable sequence needs to be modified to a CHASING watertight connector when
installed in the ROV

Port
screen
printing

Electrical parameters Remarks

UART 1/2

• Single port maximum 15V 2A, two
ports maximum shared 4A
• Rx/Tx 3.3V TTL compatible 5V

UART 3

• 25V 3A
• Rx/Tx 3.3V TTL

Located in the belly of the fuselage

LAN 1/2 16V 2A

Single port can have 20Mbps bandwidth for
stable use, more bandwidth requirements need
to be tested and confirmed by yourself

Note:
• If the power supply is sufficient, if the voltage is inconsistent, you need to complete the
voltage conversion yourself. For example, if the peripheral is an RS232 bus and the Rx/Tx
voltage is not 3.3V, you need to add voltage conversion on the wiring between the peripheral
and the ROV

• Half-duplex communication buses, such as RS485, require half-duplex communication to be
implemented by adding timing processing to the wiring or developing your own program on
the application side

How to mount peripherals on ROV?
Install peripherals on ROV

As shown in the red box in the above figure, the ROV-supported peripheral mounting points are

located above or below the front and rear of the device. When mounting, use the CHASING quick-
release connection component as follows

Quick release base Quick disassembly tablet
During installation, first install the quick-release base of the quick-release connection
component at the peripheral mounting point of the ROV and lock it. After locking, the base
protrusion should be stuck in the equipment wire rod slot. Then, install the horizontal quick-

release plate of the quick-release connection component with a bolt and fix it in the peripheral
fixable position. The size of this base is as follows

Installation method can refer to the following BP Sonar installation tutorial
• BP Sonar Chinese Pickup Tutorial
• BP Sonar English Pickup Tutorial

Recommendation:
• Buoyancy balancing of peripherals before installation can effectively reduce the impact on
ROV attitude and battery consumption
• The material package is equipped with M3 screws, which can be purchased and used with
different lengths of screws according to your needs
Establish electrical connection with ROV
Overview
Peripherals that require power or interaction need to establish an electrical connection with the
ROV, that is, connect one end of the peripheral's official cable to the cable with the CHASING
watertight connector.
Network port peripherals
Connect using the following wire harness in the purchased material package.

First, complete the cable welding according to the peripheral cable sequence and the above
figure. The right tail wire harness is defined by color as follows (ROV perspective)
• Red VCC
• Black GND
• Brown Tx +
• White Tx-
• Yellow Rx +

• Green Rx-
The ROV peripheral port corresponding to the left terminal is labeled as follows (ROV

perspective)

Then, the tail connection part is sealed by yourself or by the peripheral manufacturer.
Serial peripheral
Connect using the following wire harness in the purchased material package.

First, cut off one end of the wire marked in the figure to expose the internal wire harness.
Then, weld according to the color line sequence correspondence (ROV perspective).
• Yellow VCC
• Blue GND
• Red Rx
• Black Tx
The corresponding ROV peripheral ports are labeled as follows (ROV perspective).

Purchase parts
Please contact the corresponding sales representative to purchase the applicable parts.
How to access or control peripherals?
Confirm firmware version supports custom peripherals
• ROV firmware version
◦ ≥ 1.6.0 support peripheral expansion
◦ ≥ 1.9.4 manually configured peripherals need to be reconfigured after power-on
• Docking station firmware version
◦ ≥ 2.0.1 support peripheral expansion
◦ ≥ 2.2.2 manually configured peripherals need to be reconfigured after power-on
Version viewing method is as follows
• Chinese interface tutorial , focus on firmware version and docking station version
• English interface tutorial , pay attention to Firmware Version and Docking
station version
Power peripherals with ROV

Directly use the CHASING GO1 APP to power peripherals, the tutorial is as follows
• Chinese Interface Tutorial
• English Interface Tutorial
Interact with peripherals using a PC
Establish a communication link
Establish a communication link to connect peripherals and PCs. The connection diagram is as
follows

After establishing a communication link through ROV, serial communication becomes TCP
network communication, so
• Peripherals with official PC software can be used directly after establishing a communication
link on the PC using a virtual serial port
• Peripherals can directly use the Network Debugging Assistant to establish a communication
link on the PC in TCP Client mode. The TCP Servers that need to be connected to different
ports are as follows
◦ UART1 192.168.1.101:15000
◦ UART2 192.168.1.101:15010
◦ UART3 192.168.1.88:15000

Ethernet peripherals can be used directly after power-on.
Use virtual serial port
Use the virtual serial port tool (only support Windows) after successful installation, directly open
the software, encounter permission pop-up, please give permission, and then add the virtual
serial port as follows

The virtual serial port name COM1 can be modified by your own choice, and the protocol, IP,
and port need to be filled in correctly.
When the ROV corresponding peripheral port is correctly configured and opened (refer to the
section "Using ROV to Power Peripherals"), the TCP communication dependent on the virtual
serial port can be connected successfully, as follows

Use Network Debugging Assistant
Download the .zip file by visiting the Network Debugging Assistant address (Windows only),
unzip and double-click to open NetAssist.exe

When the ROV corresponding peripheral port is correctly configured and opened (refer to the
section "Using ROV to Power Peripherals"), after configuring the correct protocol, IP, and port,
click the Connect button to connect successfully

After the connection is successful, you can see the data reported by the peripheral in the receive
box, and enter and send the data to the peripheral in the send box.
How to integrate peripheral functions through
programming?
Configure peripheral ports
Support configuration, deletion and status acquisition of peripheral ports through HTTP API,
please refer to the peripheral port configuration API definition .

Please pay attention to distinguishing IP addresses when using.
• Fuselage abdominal UART port using IP 192.168.1.88
• Other UART and LAN ports use IP 192.168.1.101
Establish data communication
After the peripheral is powered on successfully, data communication can be carried out with the
peripheral through the network
• ROV starts TCP Server service for UART port, provides data pass-through, and the accessing
party can obtain data after connecting in TCP Client mode
◦ Please use the correct IP address.
◦ Use the forwardPort field of the GET /v1/dock/status API return value to get
the pass-through port of the UART
• LAN port peripherals can be used directly
Appendix
⚠️ Warning
• Please ensure that the peripherals used meet the electrical compatibility requirements with
the ROV interface
• Please make sure to turn off the ROV device before plugging in or unplugging the peripherals
• Please ensure that all peripheral ports of the ROV device are tightened with watertight
connectors/covers before entering the water
• Please ensure that the ROV does not dive beyond the maximum depth supported by custom
peripherals
Common serial bus

Features/pr
otocols

UART RS232 RS485 RS422

Definition Universal
asynchronous
transceiver, an
integrated circuit
used for serial
communication

Serial
communication
interface standard

A differential signal
serial
communication
interface standard

A differential
signal serial
communication
interface standard

Physical
layer

TTL level (usually 0V
and 3.3V or 5V)

Single-ended signal,
using positive and
negative voltages
(usually ± 12V).

Differential signal Differential signal

Transmissio
n mode

Asynchronous, no
need for clock lines

Asynchronous, no
need for clock lines

Asynchronous, no
need for clock lines

Asynchronous, no
need for clock
lines

Transmissio
n mode

Usually full duplex Full duplex Half duplex Full duplex

Signal line Usually 2 (TX, RX) At least 3 (TX, RX,

GND)

2 (A, B) 4 (TX +, TX-, RX +,

RX-)

Transmissio
n distance

Short distances,
usually on the same
circuit board

Shorter distances,
up to about 15
meters

Long distances, up
to 1200 meters

Long distances,
up to 1200 meters

Maximum
transmissio
n rate

Depends on the
specific
implementation

Usually up to 20Kbps Up to 10Mbps Up to 10Mbps

Number of
connected
devices

Usually 1 to 1 1 to 1 Can connect
multiple devices (up
to 32).

Can connect
multiple devices

• RS232, RS485, and RS422 are all physical layer standards for serial communication, which
define the characteristics of electrical signals, such as voltage level, signal line, transmission
method, etc.
• Differential signal transmission refers to the use of two wires to transmit signals and
represent data through the voltage difference between the two wires. This method can

effectively resist common-mode interference, improve transmission reliability and anti-
interference ability.

• Half-duplex communication refers to the situation where both parties can alternately send
and receive data, but not simultaneously.
• Full-duplex communication refers to the ability of both parties to send and receive data
simultaneously.
Change record

Version Change time Change person Change record

Xi Zhiping First edition

v0.1.0 2025.01.16 Xi Zhiping • Supplement and clarify the line sequence
perspective of wire rod restructuring
• Supplementary Version View Tutorial Video", "How to integrate the motion control
function of Mini series and M2 series ROV?

How to establish a control link with ROV equipment?
If you just want to do a connection test, you can do it directly through QGroundControl .
If you want to integrate achievements, you need to implement them through programming.

The motion control of the ROV device supports the MAVLink v1 protocol, and the connection can
be completed by integrating the MAVLink communication protocol
• The bottom layer is UDP communication
• ROV listening on : 14550 port
• The destination address when ROV sends data is currently limited
◦ When there is a mobile APP connection, only the IP address of the mobile APP will be
sent, and the port is : 14550
◦ When there is no mobile app connection, the received UDP data source address is used as
the destination address

The MAVLink protocol establishes and monitors connections based on HEARTBEAT (#0)
heartbeat data packets. The ROV device sends data packets at intervals of 1s and monitors the
received MAVLink data packets. If no MAVLink data packets are received within 3s, the
connection is considered disconnected. The following table defines the MAVLink message field

Field Name Type Values Description
type uint8_t MAV_TYPE Vehicle or component
type. For a flight
controller component,
the vehicle type
(quadrotor, helicopter,
etc.). For other
components, the
component type (e.g.
camera, gimbal, etc.).

This should be used in
preference to
component id for
identifying the
component type.
autopilot uint8_t MAV_AUTOPILOT Autopilot type/class.

Use
MAV_AUTOPILOT_INVAL
ID for components that
are not flight
controllers.

base_mode uint8_t MAV_MODE_FLAG System mode bitmap.
custom_mode uint32_t A bitfield for use for
autopilot-specific flags.
system_status uint8_t MAV_STATE System status flag.
mavlink_version uint8_t mavlink_version MAVLink version, not
writable by user, gets
added by protocol
because of magic data
type:
uint8_t_mavlink_versio
n.

Protocol SystemID, ComponetID Please use 0xFF and 0xBE

Note:
• The actual field definition order of HEARTBEAT message is different from that of the table. If
you need to implement it yourself, please refer to the [Appendix] or read the Field Reording
chapter in the MAVLink document

Recommendation:
• You can use the generation tool provided by the official to directly generate MAVLink
communication code

How to control the 6DOF movement of ROV equipment
through programming?

Default state after unlocking
The ROV device defaults to fixed depth mode after unlocking in the water, which automatically
maintains posture, depth, and heading.
How to unlock or lock ROV?
Based on the MAVLink COMMAND_LONG (76) command implementation, the following table
defines the MAVLink message field

Field Name Type Values Description
target_system uint8_t System which should execute the

command

target_component uint8_t 0 for all components Component which should execute

the command

command uint16_t MAV_CMD Command ID (of command to

send).

confirmation uint8_t 0: First transmission of this
command. 1-255: Confirmation
transmissions (e.g. for kill
command)

Confirmation transmissions for
the command

param1 float invalid: NaN Parameter 1 (for the specific

command).

param2 float invalid: NaN Parameter 2 (for the specific

command).

param3 float invalid: NaN Parameter 3 (for the specific

command).

param4 float invalid: NaN Parameter 4 (for the specific

command).

param5 float invalid: NaN Parameter 5 (for the specific

command).

param6 float invalid: NaN

Parameter 6 (for the specific
command).

param7 float invalid: NaN Parameter 7 (for the specific

command).

• target_system = 1
• target_componet = 1
• command = 400 MAV_CMD_COMPONENT_ARM_DISARM
• confirmation = 0
• param1
◦ Lock param1 = 1
◦ Unlock param1 = 0

Obtain or confirm device unlock status by parsing the base_mode field of the HEARTBEAT
message

// true: is armed
heartbeat.base_mode & MAV_MODE_FLAG_SAFETY_ARMED) == MAV_MODE_FLAG_SAFETY_ARMED
1
2

Where the MAV_MODE_FLAG_SAFETY_ARMED is defined as 0b10000000
How to control the movement of ROV equipment?
Based on the RC_CHANNELS_OVERRIDE (70) message implementation, the following table
defines the MAVLink message field

Field Name Type Units Description
target_system uint8_t System ID
target_componen
t

uint8_t Component ID

chan1_raw uint16_t us RC channel 1 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan2_raw uint16_t us

RC channel 2 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan3_raw uint16_t us RC channel 3 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan4_raw uint16_t us RC channel 4 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan5_raw uint16_t us RC channel 5 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan6_raw uint16_t us RC channel 6 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan7_raw uint16_t us RC channel 7 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

chan8_raw uint16_t us RC channel 8 value. A value of UINT16_MAX means
to ignore this field. A value of 0 means to release
this channel back to the RC radio.

The range of channel values is defined as 1100~ 1900, and the mapping of each channel is as
follows:

// +-----------+------------------+----------------------+---------------+
// | chan1_raw | up/down | up <-> down | 1900 <-> 1100 |
// +-----------+------------------+----------------------+---------------+
// | chan2_raw | pitch | up <-> down | 1100 <-> 1900 |
// +-----------+------------------+----------------------+---------------+
// | chan3_raw | forward/backward | forward <-> backword | 1900 <-> 1100 |
// +-----------+------------------+----------------------+---------------+
// | chan4_raw | yaw | left <-> right | 1100 <-> 1900 |
// +-----------+------------------+----------------------+---------------+
// | chan5_raw | left/right | left <-> right | 1100 <-> 1900 |
// +-----------+------------------+----------------------+---------------+
// | chan7_raw | roll | left <-> right | 1900 <-> 1100 |
// +-----------+------------------+----------------------+---------------+
1
2
3
4
5
6
7
8
9
10
11
12
13

Appendix
Message definition (C language)

// HEARTBEAT
typedef struct {
uint32_t custom_mode;
uint8_t type;
uint8_t autopilot;
uint8_t base_mode;
uint8_t system_status;
uint8_t mavlink_version;
} heartbeat_t;
// COMMAND_LONG
typedef struct {
float32_t param1;
float32_t param2;
float32_t param3;
float32_t param4;
float32_t param5;
float32_t param6;
float32_t param7;
uint16_t command;
uint8_t target_system;
uint8_t target_component;
uint8_t confirmation;
} command_long_t;
// RC_CHANNELS_OVERRIDE
typedef struct {
uint8_t chan1_raw;
uint8_t chan2_raw;
uint8_t chan3_raw;
uint8_t chan4_raw;
uint8_t chan5_raw;
uint8_t chan6_raw;
uint8_t chan7_raw;
uint8_t chan8_raw;
uint8_t target_system;
uint8_t target_component;
} rc_channels_override_t;
1
2
3
4
5
6
7
8
9
10
11
12
13
14
15
16
17
18
19
20
21
22
23
24
25
26
27
28
29
30
31
32
33
34
35
36
37
38

Sample code
• C
◦ Chinese description
◦ English description
Change record

Version Change time Change person Change record
v0.0.1 2025.01.20 Xi Zhiping First edition"

---
proposta finale e progetto formativo:
"TIROCINIO E TESI DA VALUTARE
Titolo del progetto: Sviluppo di un sistema integrato ROV-Boa low-cost per rilievi speditivi fotogrammetrici e monitoraggio bionomico degli ambienti marini di interesse scientifico

Obiettivi formativi:

Acquisizione di competenze trasversali nel processamento di Big Data subacquei e nella creazione di Digital Twin ad alta risoluzione.

Apprendimento di tecniche di fotogrammetria marina non invasiva per la tutela di ecosistemi vulnerabili.

Attività e Contenuti:

Integrazione hardware: stabilizzazione e tracciamento di un ROV modello Chasing Gladius Mini S tramite boa di superficie per georeferenziazione satellitare (.GPX).

Sviluppo software: programmazione in Python (OpenCV) per il "data fusion" (accoppiamento tracce GPS, dati batimetrici e immagini multi-camera, ecc).
Analisi dati: utilizzo di algoritmi SfM e Gaussian Splatting per l'analisi della biomassa marina e per la produzione di DTM e carte bionomiche e batimetriche.

Automazione GIS: sviluppo di plugin per collegare software fotogrammetrici (Agisoft Metashape / MeshRoom / Reality Scan, ecc) a QGis per la produzione di carte bionomiche/batimetriche.
Professore di Riferimento: Carlo Giannelli"

Sviluppo di un sistema integrato ROV-Boa low-cost per rilievi speditivi fotogrammetrici e monitoraggio bionomico degli ambienti marini di interesse scientifico

Fase 1: Studio preliminare e progettazione del sistema (Inizio tirocinio)
- Analisi della letteratura scientifica sui sistemi ROV-Boa esistenti, sulle tecniche di fotogrammetria subacquea e sui protocolli di monitoraggio bionomico.
- Definizione dei requisiti tecnici del sistema integrato (autonomia, portata del segnale wireless Boa-Terra, risoluzione della fotocamera del ROV).
- Selezione della componentistica low-cost ed open-source idonea (sensori, moduli di trasmissione dati, batterie, microcontrollori).

Fase 2: Integrazione hardware, software e test di laboratorio
-Assemblaggio fisico e cablaggio dei moduli di comunicazione e alimentazione all'interno della boa e del ROV.
- Configurazione e programmazione dei software di gestione per la trasmissione dei dati telemetrici e del flusso video in tempo reale dal ROV alla boa, e dalla boa alla stazione di controllo a terra.
- Calibrazione delle fotocamere in ambiente asciutto e in vasca per compensare i fenomeni di rifrazione ottica dell'acqua.
- Test di impermeabilità e galleggiamento in ambiente controllato per verificare la tenuta stagna dei componenti (pressione e bilanciamento idrostatico).

Fase 3: Campagne di campo e rilievi speditivi (Attività a mare)
- Pianificazione delle missioni di rilievo individuando i siti target di interesse scientifico (es. praterie di Posidonia oceanica, biocenosi coralligene o fondali rocciosi).
- Operazioni di deployment (lancio) e recovery (recupero) del sistema integrato ROV-Boa da banchina o da piccola imbarcazione.
- Pilotaggio del ROV per l'esecuzione di transetti fotogrammetrici speditivi, mantenendo quota e velocità costanti per garantire la corretta sovrapposizione delle immagini (overlap).
- Acquisizione simultanea dei dati ambientali (es. temp., prof.) e georeferenziazione indiretta dei fotogrammi tramite la posizione GPS della boa di superficie.

Fase 4: Post-elaborazione, ricostruzione 3D e analisi bionomica (Fase finale)
- Screening e correzione colore del dataset fotografico raccolto per ottimizzare la nitidezza e il contrasto delle immagini subacquee.
- Elaborazione fotogrammetrica dei dati tramite software dedicati (SfM) per la generazione di nuvole di punti, modelli 3D texturizzati e ortomosaici ad alta risoluzione del fondale.
- Analisi bionomica visiva sugli ortomosaici per identificare, catalogare e stimare la copertura percentuale delle specie sessili e del substrato marino.
- Confronto metrico e qualitativo dei risultati ottenuti dal sistema low-cost rispetto a metodologie di rilievo standard .

Redazione del report finale di tirocinio con l'analisi critica dei limiti e dei punti di forza del prototipo sviluppato.
Tutor Accademico
Prof. Carlo Giannelli
Data inizio tirocinio
05/06/2026
Data fine tirocinio
30/11/2026
Mesi durata tirocinio
6
Obiettivi formativi
Obiettivi Formativi Generali
- Comprendere le fasi della ricerca scientifica subacquea per la realizzazione di mappature e modelli digitali.
- Integrare le conoscenze teoriche biologiche ed informatiche con l'uso di tecnologie marine.
- Sviluppare capacità di lavoro in team multidisciplinari.

Competenze Tecnico-Operative (Uso del ROV)
- Apprendere le procedure di preparazione e checklist pre-immersione del ROV.
- Acquisire familiarità con i sistemi di pilotaggio e navigazione subacquea.
- Comprendere il funzionamento dei sensori ambientali montati sul mezzo.
- Supportare le operazioni di lancio, recupero e manutenzione ordinaria del ROV.

Raccolta Dati e Campionamento (Biologia Marina)
- Applicare protocolli scientifici per il monitoraggio degli ecosistemi marini.
- Raccogliere dati video e fotografici georeferenziati tramite il ROV.
- Coadiuvare il campionamento di campioni biologici o sedimenti mediante braccio robotico.
- Registrare i parametri chimico-fisici della colonna d'acqua durante le immersioni.

Analisi Dati e Post-Elaborazione
- Classificare gli organismi marini e i benthos tramite l'analisi dei video ROV.
- Utilizzare software specifici per l'annotazione e la catalogazione delle immagini.
- Organizzare i dati raccolti in database strutturati per l'analisi statistica.
- Partecipare alla stesura di report scientifici e mappe di distribuzione delle specie.