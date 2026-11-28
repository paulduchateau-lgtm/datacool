# ADR 0005 — Isolement réseau

Statut : accepté (phase 2)

## Décision

- Mode Mac : l'API refuse de démarrer sur une autre adresse que localhost, et filtre l'en-tête Host (protection contre le DNS rebinding : une page web ne peut pas joindre l'API locale sous un autre nom).
- Mode serveur : le conteneur Datacool n'est relié qu'à un réseau Docker `internal`, donc sans route sortante. Seul Caddy est exposé, en HTTPS.
- La télémétrie OpenTelemetry intégrée à FastAPI est désactivée explicitement, même si `FASTAPI_OTEL_AUTO_CONFIGURE` est défini.
- Les tests s'exécutent avec les connexions sortantes et la résolution DNS bloquées.

## Vérifié

- 28 nov. 2026, pile Compose de test : connexion à 1.1.1.1 depuis le conteneur refusée (« Network is unreachable »).
