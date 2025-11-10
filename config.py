"""
Configuration centralisée pour le système de classification documentaire
"""
from pathlib import Path
from dataclasses import dataclass
from typing import List

@dataclass
class Paths:
    """Chemins des dossiers du système"""
    # Dossier racine (ajuster selon votre installation)
    ROOT = Path(__file__).parent
    
    # Dossiers de traitement
    INPUT = ROOT / "input"
    PROCESSING = ROOT / "processing"
    OUTPUT = ROOT / "output"
    VALIDATION = ROOT / "validation"
    ARCHIVE = ROOT / "archive"
    QUARANTINE = ROOT / "quarantine"
    LOGS = ROOT / "logs"
    
    # Base de données
    DB_PATH = VALIDATION / "classification_log.db"
    
    @classmethod
    def create_all(cls):
        """Créer tous les dossiers nécessaires"""
        for attr_name in dir(cls):
            if not attr_name.startswith('_') and attr_name.isupper():
                attr = getattr(cls, attr_name)
                if isinstance(attr, Path) and not str(attr).endswith('.db'):
                    attr.mkdir(parents=True, exist_ok=True)


@dataclass
class Categories:
    """Catégories de classification"""
    SANTE = "SANTÉ"
    ADMINISTRATIF = "ADMINISTRATIF"
    HISTORIQUE = "HISTORIQUE"
    PERSONNEL = "PERSONNEL"
    UNKNOWN = "UNKNOWN"
    
    @classmethod
    def all(cls) -> List[str]:
        """Retourne toutes les catégories valides"""
        return [cls.SANTE, cls.ADMINISTRATIF, cls.HISTORIQUE, cls.PERSONNEL]
    
    @classmethod
    def is_valid(cls, category: str) -> bool:
        """Vérifie si une catégorie est valide"""
        return category.upper() in cls.all()


@dataclass
class ConfidenceThresholds:
    """Seuils de confiance pour le routage"""
    AUTO_VALIDATE = 0.90  # Validation automatique
    MEDIUM_PRIORITY = 0.70  # Validation manuelle priorité normale
    HIGH_PRIORITY = 0.50  # Validation manuelle priorité haute
    REJECT = 0.30  # Rejet automatique


@dataclass
class OllamaConfig:
    """Configuration Ollama"""
    MODEL = "mistral"
    BASE_URL = "http://localhost:11434"
    TEMPERATURE = 0.0
    MAX_TOKENS = 50
    TIMEOUT = 30  # secondes
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # secondes


@dataclass
class OCRConfig:
    """Configuration OCR"""
    TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"  # Windows
    TESSERACT_LANG = "fra"
    DPI = 300
    TEXT_COVERAGE_THRESHOLD = 0.05  # 5% minimum pour considérer comme PDF natif


@dataclass
class ProcessingConfig:
    """Configuration du traitement"""
    MAX_TEXT_LENGTH = 1500  # Caractères à envoyer au LLM
    STABILITY_CHECKS = 3  # Nombre de vérifications de stabilité fichier
    STABILITY_INTERVAL = 2  # Secondes entre vérifications
    BATCH_SIZE = 50  # Documents traités avant checkpoint
    CHECKPOINT_INTERVAL = 100  # Sauvegardes tous les N documents


@dataclass
class FilePatterns:
    """Patterns de fichiers à ignorer/traiter"""
    IGNORE_PATTERNS = ['.tmp', '.goutputstream', '~$', '.crdownload', '.part']
    SUPPORTED_EXTENSIONS = ['.pdf', '.docx', '.doc', '.jpg', '.jpeg', '.png', '.tiff']


# Prompt template pour classification
CLASSIFICATION_PROMPT_TEMPLATE = """Tu es un expert en classification de documents français.

TÂCHE: Classifier ce document dans UNE SEULE catégorie.

CATÉGORIES:
1. SANTÉ - Ordonnances médicales, résultats d'analyses, comptes-rendus médicaux, mutuelles, factures hospitalières
2. ADMINISTRATIF - Déclarations d'impôts, documents CAF, Pôle emploi, assurances, banque, factures, certificats administratifs
3. HISTORIQUE - Documents d'archives familiales, généalogie, actes anciens, correspondance historique
4. PERSONNEL - Courriers personnels, photos de famille, notes personnelles, diplômes

IMPORTANT:
- Réponds UNIQUEMENT au format: CATÉGORIE|CONFIANCE
- La confiance doit être entre 0.0 et 1.0
- Exemple de réponse valide: SANTÉ|0.94

DOCUMENT (extrait):
{text}

RÉPONSE:"""


# Configuration logging
LOGGING_CONFIG = {
    "rotation": "500 MB",
    "retention": "10 days",
    "compression": "zip",
    "enqueue": True,  # Thread-safe
    "backtrace": True,
    "diagnose": True
}
