"""
Traitement par lot d'un dossier de documents existants
"""
import sys
import argparse
from pathlib import Path
from tqdm import tqdm
import time
from loguru import logger

from config import Paths, FilePatterns, ConfidenceThresholds
from document_processor import DocumentProcessor
from classifier import DocumentClassifier
from database import DocumentDatabase
from utils import calculate_file_hash, copy_document


class BatchProcessor:
    """Traitement par lot de documents"""
    
    def __init__(self):
        self.processor = DocumentProcessor()
        self.classifier = DocumentClassifier()
        self.db = DocumentDatabase()
        
        self.stats = {
            'processed': 0,
            'auto_validated': 0,
            'needs_validation': 0,
            'failed': 0,
            'duplicates': 0,
            'total_time': 0.0
        }
    
    def process_directory(self, input_dir: Path, output_dir: Path = Paths.OUTPUT):
        """Traiter tous les documents d'un dossier"""
        # Collecter fichiers
        files = []
        for ext in FilePatterns.SUPPORTED_EXTENSIONS:
            files.extend(input_dir.rglob(f"*{ext}"))
        
        if not files:
            logger.warning(f"Aucun fichier trouvé dans {input_dir}")
            return
        
        logger.info(f"Trouvé {len(files)} documents à traiter")
        
        start_time = time.time()
        
        for filepath in tqdm(files, desc="Traitement", unit="doc"):
            self.process_single_document(filepath, output_dir)
        
        self.stats['total_time'] = time.time() - start_time
        self.display_summary()
    
    def process_single_document(self, filepath: Path, output_dir: Path):
        """Traiter un document unique"""
        start_time = time.time()
        
        try:
            # Vérifier doublons
            file_hash = calculate_file_hash(filepath)
            if self.db.get_by_hash(file_hash):
                self.stats['duplicates'] += 1
                return
            
            # Extraction
            result = self.processor.process_document(filepath)
            text = result['text']
            
            if not text.strip():
                raise ValueError("Texte vide")
            
            # Classification
            category, confidence = self.classifier.classify(text)
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # Router
            if confidence >= ConfidenceThresholds.AUTO_VALIDATE:
                status = "auto_validated"
                destination = output_dir / category / filepath.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                copy_document(filepath, destination)
                self.stats['auto_validated'] += 1
            else:
                status = "classified"
                destination = Paths.VALIDATION / filepath.name
                copy_document(filepath, destination)
                self.stats['needs_validation'] += 1
            
            # DB
            self.db.add_document(
                filepath=destination,
                category=category,
                confidence=confidence,
                status=status,
                processing_time_ms=processing_time_ms,
                file_hash=file_hash,
                extraction_method=result['method']
            )
            
            self.stats['processed'] += 1
        
        except Exception as e:
            logger.error(f"{filepath.name}: {e}")
            self.stats['failed'] += 1
    
    def display_summary(self):
        """Afficher résumé"""
        print("\n" + "="*60)
        print("RÉSUMÉ")
        print("="*60)
        print(f"Traités:         {self.stats['processed']}")
        print(f"Auto-validés:    {self.stats['auto_validated']}")
        print(f"À valider:       {self.stats['needs_validation']}")
        print(f"Échecs:          {self.stats['failed']}")
        print(f"Doublons:        {self.stats['duplicates']}")
        
        if self.stats['processed'] > 0:
            avg = (self.stats['total_time'] / self.stats['processed']) * 1000
            print(f"Temps moyen:     {avg:.0f}ms/doc")
        print("="*60)


def main():
    parser = argparse.ArgumentParser(description="Traitement par lot")
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Paths.OUTPUT)
    args = parser.parse_args()
    
    if not args.input.exists():
        print(f"Erreur: {args.input} n'existe pas")
        sys.exit(1)
    
    Paths.create_all()
    processor = BatchProcessor()
    processor.process_directory(args.input, args.output)


if __name__ == "__main__":
    main()
