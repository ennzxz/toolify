# Suivi des erreurs avec Sentry

Le navigateur charge localement le SDK JavaScript Sentry 10.22.0 (bundle.tracing.min.js sans la directive sourceMappingURL, licence MIT). Le fichier monitoring.js active le suivi sur HTTPS. localhost est réservé aux essais. Les autres hôtes HTTPS sont classés en production. Pour désactiver le suivi, retirer les deux scripts de index.html.

Les erreurs sont regroupées par type et emplacement. Les messages bruts, les saisies, les paramètres d’URL et les captures de session sont exclus. Les mesures de chargement sont échantillonnées à 10 %. Les requêtes vers Sentry impliquent une connexion à un service tiers. Signaler cette collecte dans la notice de confidentialité avant publication.

Pour vérifier localement, servir le site sur https://localhost puis déclencher une exception depuis un fichier JavaScript temporaire du même site. Vérifier le fichier et la ligne dans Sentry en environnement development. Retirer le fichier de test. Publier ensemble les scripts et le HTML. Les identifiants DSN sont publics. Aucun jeton privé n’est nécessaire.
