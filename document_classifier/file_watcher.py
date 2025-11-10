"""
Surveillance du dossier Google Drive avec watchdog
"""
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent
from loguru import logger

from config import Paths, FilePatterns, ProcessingConfig, ConfidenceThresholds
from document_processor import DocumentProcessor
from classifier import DocumentClassifier
from database import DocumentDatabase
from utils import move_document, calculate_file_hash


class DocumentHandler(FileSystemEventHandler):
    """Handler pour traiter les nouveaux documents"""
    
    def __init__(self):
        self.processor = DocumentProcessor()
        self.classifier = DocumentClassifier()
        self.db = DocumentDatabase()
        logger.info("DocumentHandler initialisé")
    
    def on_created(self, event: FileSystemEvent):
        """Callback quand un nouveau fichier est créé"""
        if event.is_directory:
            return
        
        filepath = Path(event.src_path)
        
        # Ignorer fichiers temporaires
        if self._should_ignore(filepath):
            logger.debug(f"Ignoré (temporaire): {filepath.name}")
            return
        
        # Vérifier format supporté
        if filepath.suffix.lower() not in FilePatterns.SUPPORTED_EXTENSIONS:
            logger.warning(f"Format non supporté: {filepath.name}")
            return
        
        # Attendre stabilisation du fichier
        if not self._is_file_stable(filepath):
            logger.warning(f"Fichier instable (sync en cours?): {filepath.name}")
            return
        
        logger.info(f"Nouveau document détecté: {filepath.name}")
        
        # Traiter document
        self.process_document(filepath)
    
    def _should_ignore(self, filepath: Path) -> bool:
        """Vérifier si fichier doit être ignoré"""
        name = filepath.name.lower()
        return any(pattern in name for pattern in FilePatterns.IGNORE_PATTERNS)
    
    def _is_file_stable(self, filepath: Path, 
                       checks: int = ProcessingConfig.STABILITY_CHECKS,
                       interval: int = ProcessingConfig.STABILITY_INTERVAL) -> bool:
        """
        Vérifier que le fichier est stable (synchronisation terminée)
        """
        try:
            if not filepath.exists():
                return False
            
            prev_size = filepath.stat().st_size
            
            for i in range(checks):
                time.sleep(interval)
                
                if not filepath.exists():
                    logger.warning(f"Fichier disparu: {filepath.name}")
                    return False
                
                curr_size = filepath.stat().st_size
                
                if curr_size != prev_size:
                    logger.debug(f"Taille change: {prev_size} → {curr_size} bytes")
                    return False
                
                prev_size = curr_size
            
            logger.debug(f"Fichier stable: {filepath.name} ({prev_size} bytes)")
            return True
        
        except Exception as e:
            logger.error(f"Erreur vérification stabilité: {e}")
            return False
    
    def process_document(self, filepath: Path):
        """
        Traiter un document complet
        """
        start_time = time.time()
        processing_path = None
        
        try:
            # 1. Vérifier doublons
            file_hash = calculate_file_hash(filepath)
            existing = self.db.get_by_hash(file_hash)
            
            if existing:
                logger.warning(f"Doublon détecté: {filepath.name}")
                archive_path = Paths.ARCHIVE / f"{filepath.stem}_duplicate{filepath.suffix}"
                move_document(filepath, archive_path)
                return
            
            # 2. Déplacer vers processing
            processing_path = Paths.PROCESSING / filepath.name
            move_document(filepath, processing_path)
            logger.info(f"Déplacé vers processing: {filepath.name}")
            
            # 3. Extraction texte
            logger.info(f"Extraction texte: {filepath.name}")
            extraction_result = self.processor.process_document(processing_path)
            text = extraction_result['text']
            extraction_method = extraction_result['method']
            
            if not text or not text.strip():
                raise ValueError("Aucun texte extrait")
            
            # 4. Classification
            logger.info(f"Classification: {filepath.name}")
            category, confidence = self.classifier.classify(text)
            
            # 5. Temps traitement
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # 6. Router selon confiance
            if confidence >= ConfidenceThresholds.AUTO_VALIDATE:
                status = "auto_validated"
                destination = Paths.OUTPUT / category / processing_path.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                move_document(processing_path, destination)
                logger.success(f"✓ Auto-validé: {category} ({confidence:.2%})")
            
            else:
                status = "classified"
                destination = Paths.VALIDATION / processing_path.name
                move_document(processing_path, destination)
                logger.info(f"→ Validation manuelle: {category} ({confidence:.2%})")
            
            # 7. Enregistrer DB
            self.db.add_document(
                filepath=destination,
                category=category,
                confidence=confidence,
                status=status,
                processing_time_ms=processing_time_ms,
                file_hash=file_hash,
                extraction_method=extraction_method
            )
            
            logger.success(f"Document traité en {processing_time_ms}ms")
        
        except Exception as e:
            logger.error(f"Erreur traitement {filepath.name}: {e}")
            
            if processing_path and processing_path.exists():
                quarantine_path = Paths.QUARANTINE / filepath.name
                move_document(processing_path, quarantine_path)
            
            self.db.add_document(
                filepath=filepath,
                category=None,
                confidence=0.0,
                status="failed",
                error_message=str(e),
                processing_time_ms=int((time.time() - start_time) * 1000)
            )


class FileWatcher:
    """Surveillant de dossier avec watchdog"""
    
    def __init__(self, watch_path: Path = Paths.INPUT):
        self.watch_path = watch_path
        self.watch_path.mkdir(parents=True, exist_ok=True)
        
        self.observer = Observer()
        self.handler = DocumentHandler()
        
        logger.info(f"FileWatcher configuré pour: {watch_path}")
    
    def start(self):
        """Démarrer la surveillance"""
        self.observer.schedule(
            self.handler,
            path=str(self.watch_path),
            recursive=False
        )
        
        self.observer.start()
        logger.success(f"🔍 Surveillance démarrée: {self.watch_path}")
        logger.info("En attente de nouveaux documents...")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        """Arrêter la surveillance"""
        logger.info("Arrêt de la surveillance...")
        self.observer.stop()
        self.observer.join()
        logger.info("Surveillance arrêtée")
