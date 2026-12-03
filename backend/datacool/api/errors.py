"""Error envelope of API v1: {"error": {"code", "message", "details"}}.

``code`` is stable and documented (clients branch on it); ``message`` is
French and may change. Handlers never echo request contents back: a
validation error lists field locations, not the values sent (which may be
document text).
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

# code → (HTTP status, default message). The catalogue is part of the contract.
CODES: dict[str, tuple[int, str]] = {
    "unauthorized": (401, "Authentification requise."),
    "invalid_token": (401, "Jeton invalide."),
    "origin_refused": (403, "Requête refusée (origine)."),
    "forbidden_scope": (403, "Ce compte n'a pas le droit requis pour cette opération."),
    "account_not_found": (404, "Compte de service introuvable."),
    "account_exists": (409, "Un compte de service porte déjà ce nom."),
    "category_mismatch": (409, "Cet identifiant externe désigne déjà une entité d'une autre catégorie."),
    "not_found": (404, "Ressource introuvable."),
    "project_not_found": (404, "Projet introuvable."),
    "document_not_found": (404, "Document introuvable."),
    "export_not_found": (404, "Export introuvable."),
    "export_empty": (404, "Cet export ne contient aucun fichier."),
    "export_not_single": (409, "Cet export ne contient pas exactement un fichier : télécharger l'archive."),
    "issue_not_found": (404, "Problème introuvable."),
    "entity_not_found": (404, "Élément du référentiel introuvable."),
    "job_not_found": (404, "Tâche introuvable."),
    "transmission_not_found": (404, "Transmission introuvable."),
    "column_not_found": (404, "Colonne introuvable."),
    "transmission_not_restorable": (409, "Transmission refusée : aucune correspondance à restaurer."),
    "text_too_large": (413, "Texte trop long pour une transmission synchrone."),
    "transmission_blocked": (422, "Transmission refusée : une information protégée resterait en clair."),
    "restore_reference_required": (422, "Indiquer exactement un export ou une version du référentiel."),
    "privacy_engine_unavailable": (503, "Moteur de confidentialité indisponible : rien n'a été transmis."),
    "method_not_allowed": (405, "Méthode non permise."),
    "nothing_to_undo": (409, "Rien à annuler pour cet élément."),
    "job_not_resumable": (409, "Seule une tâche interrompue ou échouée peut reprendre."),
    "idempotency_in_progress": (409, "Une requête avec cette clé d'idempotence est en cours."),
    "upload_too_large": (413, "Fichier trop volumineux."),
    "validation_error": (422, "Requête invalide."),
    "unknown_policy": (422, "Politique inconnue."),
    "invalid_policy": (422, "Politique invalide : voir details.problems."),
    "invalid_column_rule": (422, "Règle de colonne impossible : voir details.reason."),
    "not_structured": (422, "Ce document n'est pas un fichier de données structurées traité."),
    "unknown_job_kind": (422, "Type de tâche inconnu."),
    "unsupported_format": (422, "Format non pris en charge."),
    "action_not_allowed": (422, "Action non permise pour ce problème."),
    "invalid_decision": (422, "Décision impossible."),
    "destination_mac_only": (422, "Destination locale réservée au mode Mac."),
    "destination_outside_root": (422, "Destination hors du dossier d'export."),
    "idempotency_conflict": (422, "Clé d'idempotence déjà utilisée pour une autre requête."),
    "invalid_idempotency_key": (422, "Clé d'idempotence invalide."),
    "model_not_found": (404, "Modèle inconnu."),
    "model_install_mac_only": (422, "Le modèle s'installe ainsi seulement dans l'application Mac."),
    "model_install_busy": (409, "Une installation de ce modèle est déjà en cours."),
    "archive_size_mismatch": (422, "Ce fichier n'a pas la taille de l'archive attendue."),
    "import_interrupted": (400, "Envoi du fichier interrompu."),
    "internal_error": (500, "Erreur interne."),
}


class ApiError(Exception):
    def __init__(self, code: str, message: str | None = None, details: dict | None = None) -> None:
        status, default = CODES[code]
        super().__init__(code)
        self.code, self.status, self.message, self.details = code, status, message or default, details or {}


def body(code: str, message: str | None = None, details: dict | None = None) -> dict:
    return {"error": {"code": code, "message": message or CODES[code][1], "details": details or {}}}


def response(code: str, message: str | None = None, details: dict | None = None,
             headers: dict | None = None) -> JSONResponse:
    return JSONResponse(body(code, message, details), status_code=CODES[code][0], headers=headers)


_STATUS_CODES = {401: "unauthorized", 403: "origin_refused", 404: "not_found", 405: "method_not_allowed",
                 413: "upload_too_large", 422: "validation_error"}


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api(_: Request, exc: ApiError) -> JSONResponse:
        return response(exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = [{"loc": [str(x) for x in e.get("loc", ())], "type": e.get("type")} for e in exc.errors()]
        return response("validation_error", details={"fields": fields})

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return response(_STATUS_CODES.get(exc.status_code, "internal_error"))

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        return response("internal_error")  # the exception text may quote a document
