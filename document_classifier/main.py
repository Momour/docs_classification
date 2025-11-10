"""
Script principal - Surveillance continue du dossier Google Drive
"""
import sys
from loguru import logger

from config import Paths, LOGGING_CONFIG
from file_watcher import FileWatcher
from database import DocumentDatabase


def setup_logging():
    """Configurer le système de logs"""
    # Supprimer handler par défaut
    logger.remove()
    
    # Console (développement)
    logger.add(
        sys.stderr,
        level="INFO",
        colorize=True,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>"
    )
    
    # Logs application
    logger.add(
        Paths.LOGS / "app.log",
        level="DEBUG",
        rotation=LOGGING_CONFIG["rotation"],
        retention=LOGGING_CONFIG["retention"],
        compression=LOGGING_CONFIG["compression"],
        enqueue=LOGGING_CONFIG["enqueue"],
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    )
    
    # Logs erreurs
    logger.add(
        Paths.LOGS / "error.log",
        level="ERROR",
        rotation="100 MB",
        retention="30 days",
        backtrace=LOGGING_CONFIG["backtrace"],
        diagnose=LOGGING_CONFIG["diagnose"],
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}\n{exception}"
    )
    
    # Logs JSON structurés
    logger.add(
        Paths.LOGS / "structured.json",
        level="INFO",
        rotation="1 day",
        serialize=True
    )
    
    logger.info("Système de logs configuré")


def verify_dependencies():
    """Vérifier que toutes les dépendances sont installées"""
    missing = []
    
    try:
        import fitz
    except ImportError:
        missing.append("PyMuPDF")
    
    try:
        import pytesseract
    except ImportError:
        missing.append("pytesseract")
    
    try:
        import ollama
    except ImportError:
        missing.append("ollama")
    
    try:
        import watchdog
    except ImportError:
        missing.append("watchdog")
    
    try:
        import cv2
    except ImportError:
        missing.append("opencv-python")
    
    if missing:
        logger.error(f"Dépendances manquantes: {', '.join(missing)}")
        logger.error("Installez-les avec: pip install -r requirements.txt")
        return False
    
    logger.info("✓ Toutes les dépendances sont installées")
    return True


def verify_ollama():
    """Vérifier qu'Ollama est accessible"""
    try:
        from classifier import DocumentClassifier
        classifier = DocumentClassifier()
        
        if classifier.test_connection():
            logger.info("✓ Ollama est accessible et opérationnel")
            return True
        else:
            logger.error("Ollama non accessible")
            return False
    
    except Exception as e:
        logger.error(f"Erreur vérification Ollama: {e}")
        logger.error("Vérifiez qu'Ollama est lancé: ollama serve")
        logger.error("Et que le modèle est téléchargé: ollama pull mistral")
        return False


def display_banner():
    """Afficher bannière de démarrage"""
    banner = """
    ╔═══════════════════════════════════════════════════════╗
    ║   Système de Classification Automatique Documents    ║
    ║                  Ollama + Python                      ║
    ╚═══════════════════════════════════════════════════════╝
    """
    print(banner)
    logger.info("Initialisation du système...")


def display_stats(db: DocumentDatabase):
    """Afficher statistiques"""
    stats = db.get_statistics()
    
    print("\n" + "="*60)
    print("STATISTIQUES")
    print("="*60)
    print(f"Total documents:        {stats.get('total', 0)}")
    print(f"En attente validation:  {stats.get('pending_validation', 0)}")
    print(f"Confiance moyenne:      {stats.get('avg_confidence', 0):.2%}")
    print(f"Temps traitement moy:   {stats.get('avg_processing_time_ms', 0):.0f}ms")
    
    print("\nPar statut:")
    for status, count in stats.get('by_status', {}).items():
        print(f"  {status:20s}: {count}")
    
    print("\nPar catégorie:")
    for category, count in stats.get('by_category', {}).items():
        print(f"  {category:20s}: {count}")
    
    print("="*60 + "\n")


def main():
    """Point d'entrée principal"""
    # Bannière
    display_banner()
    
    # Setup logging
    setup_logging()
    
    # Créer structure de dossiers
    logger.info("Création de la structure de dossiers...")
    Paths.create_all()
    
    # Vérifier dépendances
    logger.info("Vérification des dépendances...")
    if not verify_dependencies():
        sys.exit(1)
    
    # Vérifier Ollama
    logger.info("Vérification d'Ollama...")
    if not verify_ollama():
        sys.exit(1)
    
    # Initialiser base de données
    logger.info("Initialisation de la base de données...")
    db = DocumentDatabase()
    
    # Afficher statistiques
    display_stats(db)
    
    # Démarrer surveillance
    logger.info("Démarrage de la surveillance...")
    watcher = FileWatcher(watch_path=Paths.INPUT)
    
    try:
        watcher.start()
    except KeyboardInterrupt:
        logger.info("\n\nArrêt demandé par l'utilisateur")
        watcher.stop()
        
        # Stats finales
        print("\n")
        display_stats(db)
        
        logger.info("Système arrêté proprement")


if __name__ == "__main__":
    main()
