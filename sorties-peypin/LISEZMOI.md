# Sorties autour de Peypin, version autonome

Cette application ne dépend pas de Claude. Une fois installée, elle recharge seule,
plusieurs fois par jour, les événements publiés par les offices de tourisme.
L'hébergement et la mise à jour sont gratuits avec un compte GitHub.

## Installation (une seule fois, sur un ordinateur, environ 10 minutes)

1. Décompressez le dossier.
2. Créez un compte gratuit sur https://github.com, ou connectez-vous.
3. En haut à droite : **+** puis **New repository**. Nom : `sorties`. Choisissez **Public**, puis **Create repository**.
4. Sur la page qui s'ouvre, cliquez sur **uploading an existing file**.
   Glissez tout le contenu du dossier, y compris le dossier `.github`, puis **Commit changes**.
   - Si `.github` n'apparaît pas dans la liste : **Add file > Create new file**, tapez le nom
     `.github/workflows/actualiser.yml`, collez le contenu de `workflow-a-copier.txt`, puis **Commit changes**.
5. **Settings > Pages** : sous **Source**, choisissez **GitHub Actions**.
6. Onglet **Actions > Actualiser les sorties > Run workflow**. Attendez la coche verte (1 à 3 minutes).
   Une première exécution en rouge, lancée avant l'étape 5, est normale.
7. Votre adresse : `https://VOTRE-NOM.github.io/sorties/`. Ouvrez-la sur le téléphone,
   puis « Sur l'écran d'accueil » (iPhone) ou « Installer / Ajouter à l'écran d'accueil » (Android).

L'adresse est publique : toute personne qui la connaît peut ouvrir la page.
Vos favoris et vos suppressions restent sur votre téléphone.

## Ce qui s'actualise seul

- Les sorties des communes suivies et les concerts de gospel des Bouches-du-Rhône et du Var,
  quand un office de tourisme les a publiés.
- Les dates, les marchés habituels, et le retrait de ce qui est passé.
- Le lien vers les séances du jour au Pathé Plan de Campagne, et le lien vers le CGR de La Ciotat.

## Ce qui ne s'actualise pas seul

- Les horaires des films : ceux de l'application s'arrêtent le 5 janvier 2027. Ensuite, les liens ouvrent le site du cinéma.
- Les heures et les tarifs des nouvelles sorties : le fichier officiel ne donne que les dates.
  L'application affiche « Horaire sur la fiche ».
- Les annonces des agendas privés (Bambins de Marseille, Var Actu...) et les annulations de dernière minute.

## Ajouter une sortie à la main

Dans GitHub, ouvrez `selection.json`, cliquez sur le crayon et ajoutez une ligne dans `sorties` :

    {"i":"masortie","t":"Titre","c":"Aubagne","k":"Fêtes","p":"Gratuit","l":"Adresse","n":"Remarque","u":"https://...","h":[14.5,17],"d":["2027-02-14"]},

`h` : début et fin en heures (14.5 = 14h30, fin 0 si inconnue). `i` : un nom unique, en lettres.

## En cas de panne

GitHub vous écrit si une mise à jour échoue, et le site garde les données précédentes.
Si rien n'a été rechargé depuis 3 jours, l'application l'affiche en bas de page.

Données : DATAtourisme, Licence Ouverte 2.0, via data.gouv.fr.
