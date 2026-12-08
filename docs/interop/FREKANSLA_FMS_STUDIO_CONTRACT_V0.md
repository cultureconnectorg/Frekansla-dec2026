# Contrat d'interopérabilité FREKANSLA ↔ FMS Studio — v0

Statut : **v0, prototype**. Ce contrat décrit ce que le code de `backend/server.py` fait réellement. Rien n'est présenté comme connecté ou attesté au-delà de ce qui est vérifié par les tests.

Schéma formel de l'objet : [fk_object.v0.schema.json](fk_object.v0.schema.json).

## 1. Objet FK (`fk_version` 0.1)

Produit par `POST /api/certify` (`build_fk_object`). Champs de premier niveau : `fk_version`, `object_id`, `manifest`, `identity`, `content`, `rights`, `credentials`, `provenance`, `proofs`.

- `manifest.content_hash` : SHA-256 de la forme canonique (JSON trié, compact) de `content`.
- `proofs.signature` : signature Ed25519 du **payload signable** = l'objet sans `proofs.signature` et sans `provenance`.
- `proofs.signature.signed_fields_hash` : SHA-256 du payload signable.
- `proofs.signature.did` : DID `did:frek:<empreinte>` de l'émetteur.
- `proofs.signature.public_key` : **optionnelle et informative**. Elle ne fait jamais foi (voir §2).

## 2. Vérification d'authenticité

Endpoints : `POST /api/verify` (objet fourni), `GET /api/objects/{object_id}/verify` (objet stocké), `POST /api/diagnostics` (commande `verify`).

Règle de confiance : **la clé de vérification est celle du registre FREK-ID serveur (`frek_identity`) pour le DID annoncé dans `proofs.signature.did`**. La clé présente dans l'objet n'est jamais utilisée comme clé de vérification. Si elle est présente, elle doit être identique à la clé enregistrée (`issuer_key_match`), sinon l'objet est `INVALID`.

Verdicts :

| Résultat | Motif (`reason_code`) | Cas |
|---|---|---|
| `AUTHENTIC` | `issuer_verified` | DID enregistré, actif, clé présente, signature valide, hash de contenu et hash des champs signés concordants |
| `UNVERIFIABLE` | `signature_missing` | bloc de signature absent ou mal formé |
| `UNVERIFIABLE` | `issuer_unknown` | DID absent du registre |
| `UNVERIFIABLE` | `issuer_inactive` | identité désactivée |
| `UNVERIFIABLE` | `key_absent` | aucune clé enregistrée pour ce DID |
| `UNVERIFIABLE` | `unsupported_algorithm` | `alg` différent de `Ed25519` |
| `UNVERIFIABLE` | `malformed_object` | structure non vérifiable |
| `INVALID` | `issuer_key_mismatch`, `signature_invalid`, `signed_fields_mismatch`, `content_hash_mismatch` | altération ou clé étrangère ; `tampered: true` |

Aucun objet n'est `AUTHENTIC` sans signature vérifiée sous la clé enregistrée. Un objet mal formé reçoit une réponse 200 avec un verdict propre, jamais une erreur 500.

## 3. Statuts externes

Les statuts externes sont déclarés honnêtement. `POST /api/objects/{id}/publish` renvoie `simulated: true` et :

- `FREKCORE` : `not_connected`
- `DAW_SYNC` : `not_connected`
- `HARDWARE` : `not_attested`

Le credential L2 (`hardware_attestation`) est marqué `status: not_attested` et `simulated: true`. Aucune valeur `synced` ou `attested` n'est produite tant qu'une connexion réelle n'existe pas.

## 4. Contrat avec FMS Studio

- FMS Studio consomme un objet FK via `POST /api/verify` ou en lisant l'objet, puis en affichant le **verdict du serveur**, jamais un verdict recalculé côté client.
- FMS Studio ne doit traiter comme authentique que `result == "AUTHENTIC"`. `UNVERIFIABLE` et `INVALID` sont des états distincts et ne doivent pas être confondus.
- FMS Studio n'engage rien à partir d'un objet FK (signature, cession de droits, publication, paiement) sans validation humaine dans FMS OS.
- `org_id` ou tout identifiant de tiers ne doit pas être injecté dans l'objet FK par FMS Studio ; l'objet est produit par FREKANSLA.

## 5. Limites connues (v0)

- Le registre FREK-ID est celui d'une instance FREKANSLA : la confiance dans une clé dépend de cette instance.
- L2 (secure element) et l'ancrage (`anchor`) sont simulés.
- Aucune rotation de clé ni révocation n'est encore définie : désactiver l'identité (`active: false`) rend le DID `UNVERIFIABLE`.
- Aucune clé réelle n'est contenue dans ce document ni dans le schéma.
