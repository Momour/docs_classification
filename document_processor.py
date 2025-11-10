"""
Extraction de texte depuis documents multi-formats (PDF, DOCX, images)
"""
import fitz  # PyMuPDF
import pytesseract
import cv2
import numpy as np
import docx2txt
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image
from loguru import logger

from config import OCRConfig, ProcessingConfig


class DocumentProcessor:
    """Processeur pour extraction de texte multi-format"""
    
    def __init__(self):
        # Configuration Tesseract
        pytesseract.pytesseract.tesseract_cmd = OCRConfig.TESSERACT_CMD
        logger.info("DocumentProcessor initialisé")
    
    def process_document(self, filepath: Path) -> Dict[str, Any]:
        """
        Extraire texte d'un document
        
        Returns:
            dict avec 'text', 'method', 'needs_ocr', 'page_count'
        """
        ext = filepath.suffix.lower()
        
        try:
            if ext == '.pdf':
                return self._process_pdf(filepath)
            elif ext == '.docx':
                return self._process_docx(filepath)
            elif ext in ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']:
                return self._process_image(filepath)
            else:
                raise ValueError(f"Format non supporté: {ext}")
        
        except Exception as e:
            logger.error(f"Erreur extraction {filepath.name}: {e}")
            raise
    
    def _process_pdf(self, filepath: Path) -> Dict[str, Any]:
        """Traiter PDF (natif ou scanné)"""
        doc = fitz.open(filepath)
        
        needs_ocr = self._needs_ocr(doc)
        
        if needs_ocr:
            logger.debug(f"{filepath.name}: PDF scanné, OCR nécessaire")
            text = self._extract_pdf_ocr(doc)
            method = "ocr"
        else:
            logger.debug(f"{filepath.name}: PDF natif, extraction directe")
            text = self._extract_pdf_native(doc)
            method = "native"
        
        page_count = len(doc)
        doc.close()
        
        return {
            'text': text,
            'method': method,
            'needs_ocr': needs_ocr,
            'page_count': page_count
        }
    
    def _needs_ocr(self, doc: fitz.Document, threshold: float = OCRConfig.TEXT_COVERAGE_THRESHOLD) -> bool:
        """
        Déterminer si PDF nécessite OCR
        
        Calcule le ratio de couverture texte / surface totale
        """
        if len(doc) == 0:
            return False
        
        # Tester seulement les 3 premières pages pour performance
        pages_to_check = min(3, len(doc))
        
        total_area = 0.0
        text_area = 0.0
        
        for page_num in range(pages_to_check):
            page = doc[page_num]
            total_area += abs(page.rect)
            
            # Extraire blocs de texte
            blocks = page.get_text("dict")["blocks"]
            for block in blocks:
                if block.get('type') == 0:  # Bloc texte
                    bbox = fitz.Rect(block['bbox'])
                    text_area += abs(bbox)
        
        coverage = text_area / total_area if total_area > 0 else 0
        
        logger.debug(f"Couverture texte: {coverage:.2%} (seuil: {threshold:.2%})")
        return coverage < threshold
    
    def _extract_pdf_native(self, doc: fitz.Document) -> str:
        """Extraction texte PDF natif"""
        text_parts = []
        
        for page in doc:
            text = page.get_text()
            if text.strip():
                text_parts.append(text)
        
        return "\n\n".join(text_parts)
    
    def _extract_pdf_ocr(self, doc: fitz.Document) -> str:
        """Extraction texte PDF scanné via OCR"""
        text_parts = []
        
        # Convertir chaque page en image et faire OCR
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Convertir en image haute résolution
            mat = fitz.Matrix(OCRConfig.DPI / 72, OCRConfig.DPI / 72)
            pix = page.get_pixmap(matrix=mat)
            
            # Convertir en format PIL
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            # Preprocessing pour améliorer OCR
            img_processed = self._preprocess_image(np.array(img))
            
            # OCR
            text = pytesseract.image_to_string(
                img_processed,
                lang=OCRConfig.TESSERACT_LANG,
                config='--psm 3'  # Automatic page segmentation
            )
            
            if text.strip():
                text_parts.append(text)
        
        return "\n\n".join(text_parts)
    
    def _process_image(self, filepath: Path) -> Dict[str, Any]:
        """Traiter image via OCR"""
        logger.debug(f"{filepath.name}: Image, OCR nécessaire")
        
        # Charger image
        img = cv2.imread(str(filepath))
        
        # Preprocessing
        img_processed = self._preprocess_image(img)
        
        # OCR
        text = pytesseract.image_to_string(
            img_processed,
            lang=OCRConfig.TESSERACT_LANG,
            config='--psm 3'
        )
        
        return {
            'text': text,
            'method': 'ocr',
            'needs_ocr': True,
            'page_count': 1
        }
    
    def _process_docx(self, filepath: Path) -> Dict[str, Any]:
        """Traiter document DOCX"""
        logger.debug(f"{filepath.name}: DOCX, extraction docx2txt")
        
        text = docx2txt.process(str(filepath))
        
        return {
            'text': text,
            'method': 'docx2txt',
            'needs_ocr': False,
            'page_count': None  # DOCX n'a pas de pages fixes
        }
    
    def _preprocess_image(self, img: np.ndarray) -> np.ndarray:
        """
        Preprocessing image pour améliorer OCR
        
        Étapes:
        1. Conversion grayscale
        2. Débruitage
        3. Redressement (deskewing)
        4. Binarisation adaptative
        """
        # Grayscale
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img.copy()
        
        # Débruitage
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        
        # Deskewing (correction rotation)
        coords = np.column_stack(np.where(denoised > 0))
        if len(coords) > 0:
            angle = cv2.minAreaRect(coords)[-1]
            angle = -(90 + angle) if angle < -45 else -angle
            
            if abs(angle) > 0.5:  # Corriger seulement si rotation significative
                h, w = denoised.shape
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, angle, 1.0)
                rotated = cv2.warpAffine(denoised, M, (w, h), 
                                        flags=cv2.INTER_CUBIC,
                                        borderMode=cv2.BORDER_REPLICATE)
            else:
                rotated = denoised
        else:
            rotated = denoised
        
        # Binarisation adaptative
        binary = cv2.adaptiveThreshold(
            rotated,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )
        
        return binary
    
    def extract_preview_text(self, filepath: Path, max_length: int = ProcessingConfig.MAX_TEXT_LENGTH) -> str:
        """
        Extraire preview de texte pour classification
        
        Args:
            filepath: Chemin du fichier
            max_length: Longueur maximale du texte
        
        Returns:
            Texte tronqué
        """
        result = self.process_document(filepath)
        text = result['text']
        
        if not text or not text.strip():
            logger.warning(f"{filepath.name}: Aucun texte extrait")
            return ""
        
        # Nettoyer et tronquer
        text = text.strip()
        if len(text) > max_length:
            text = text[:max_length] + "..."
        
        return text
