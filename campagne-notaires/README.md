# Campagne e-mail notaires – Clermont-Ferrand + 10 km

| Fichier | Contenu |
|---|---|
| `fichier-notaires-clermont-10km.csv` | 31 études prêtes à contacter (source : annuaire immobilier.notaires.fr, rayon 10 km, décembre 2026), avec e-mail de contact, formule d'appel prête et colonnes de suivi. S'ouvre dans Excel ou Google Sheets (séparateur `;`). |
| `notaires-en-attente-verification.csv` | 4 études retirées pour l'instant, dont l'adresse e-mail reste à confirmer (Perraud, Aubière, Gerzat, Lempdes). À réintégrer une fois vérifiées. |
| `sequence-emails.md` | Les 3 e-mails (E1, relance E2, dernier message E3), les objets à tester et la trame d'appel. |
| `email-E1-notaires.html` | Version mise en forme de l'E1 (charte orange / bleu nuit, touches manuscrites). |

## 1. Avant l'envoi (½ journée)
1. **E-mails** : les 31 études de la liste ont une adresse vérifiable. Ce sont les adresses publiques des offices, relevées sur l'annuaire de la Chambre des notaires d'Auvergne (cina.notaires.fr), notaires.fr ou le site de l'office. Les 4 adresses douteuses ont été mises de côté dans `notaires-en-attente-verification.csv`. Pour toucher la bonne personne, demandez au premier appel le nom et l'e-mail du ou de la négociateur·rice.
2. **Logo** : il est intégré (`logo-a-la-lucarne-blanc.png` sur le bandeau bleu nuit ; `logo-a-la-lucarne.png` pour les fonds clairs). Avant l'envoi, importez-le dans votre outil d'e-mailing ou sur votre site et remplacez le `src` de l'image par son adresse en ligne.
3. **Faire valider le volet honoraires** par le réseau À La Lucarne (titulaire de la carte T). Le partage d'honoraires entre un notaire et un agent immobilier est encadré par les règles de la profession notariale. C'est pour cela que le texte parle d'un « cadre défini ensemble » plutôt que de « partage de commission ».
4. **S'envoyer un test** sur Gmail et Outlook pour vérifier l'affichage.

## 2. Envoi
- **Outil** : publipostage Gmail (extension type GMass / YAMM) ou Brevo (gratuit jusqu'à 300 e-mails par jour). Envoyez depuis votre adresse **@alalucarne.com**, pas depuis une adresse personnelle.
- **Rythme** : 10 à 11 études par jour sur 3 jours (priorité A → B → C) plutôt que 31 d'un coup. Cela protège la délivrabilité et vous laisse le temps de rappeler.
- **Créneau** : mardi ou jeudi, entre 8 h 30 et 9 h 30.
- **Priorité** : A = 3 notaires ou plus (plus de dossiers de vente), B = 2, C = 1.

## 3. Calendrier type (si démarrage le mardi 5 janvier 2027)
> Mieux vaut éviter la période des fêtes : les études sont saturées par les signatures de fin d'année.

| Date | Action |
|---|---|
| Mar 5 → jeu 7 janv. | E1 (lots A, B, C) |
| Lun 11 → mer 13 janv. | E2, dans le même fil |
| Jeu 14 → ven 15 janv. | Appels |
| Jeu 21 → ven 22 janv. | E3 aux études qui n'ont pas répondu |

## 4. Règles à respecter (prospection B2B)
- La prospection par e-mail auprès de professionnels est autorisée sans accord préalable, **si le message concerne leur activité** (c'est le cas ici). Il faut aussi indiquer clairement l'expéditeur et **permettre de se désinscrire** : c'est la mention « STOP » en bas de chaque e-mail.
- Tenir une liste des « STOP » et ne plus jamais écrire à ces études.
- N'utiliser que des adresses professionnelles publiques (celles de l'office).

## 5. Indicateurs à suivre (colonnes du fichier)
- Taux de réponse visé : **10 à 15 %**, soit 3 à 5 échanges sur 31 études.
- Objectif : **2 rendez-vous** et **1 premier mandat ou bien confié** dans les 2 mois.
