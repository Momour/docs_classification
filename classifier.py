"""
Classification de documents via Ollama (Mistral local)
"""
import re
import time
from typing import Tuple, Optional
from pathlib import Path
import ollama
from loguru import logger

from config import (
    OllamaConfig, 
    Categories, 
    CLASSIFICATION_PROMPT_TEMPLATE,
    ProcessingConfig
)


class DocumentClassifier:
    """Classificateur de documents utilisant Ollama"""
    
    def __init__(self):
        self.model = OllamaConfig.MODEL
        self.client = ollama.Client(host=OllamaConfig.BASE_URL)
        self._verify_model()
        logger.info(f"Classifier initialisé avec modèle: {self.model}")
    
    def _verify_model(self):
        """Vérifier que le modèle Ollama est disponible"""
        try:
            models = self.client.list()
            available = [m['name'] for m in models['models']]
            
            if self.model not in available and f"{self.model}:latest" not in available:
                logger.error(f"Modèle {self.model} non trouvé. Disponibles: {available}")
                logger.error(f"Exécutez: ollama pull {self.model}")
                raise RuntimeError(f"Modèle {self.model} non disponible")
            
            logger.info(f"Modèle {self.model} vérifié et disponible")
        
        except Exception as e:
            logger.error(f"Erreur connexion Ollama: {e}")
            logger.error("Vérifiez qu'Ollama est lancé: ollama serve")
            raise
    
    def classify(self, text: str, retries: int = OllamaConfig.MAX_RETRIES) -> Tuple[str, float]:
        """
        Classifier un document
        
        Args:
            text: Texte du document
            retries: Nombre de tentatives en cas d'erreur
        
        Returns:
            (catégorie, confiance)
        """
        if not text or not text.strip():
            logger.warning("Texte vide fourni pour classification")
            return Categories.UNKNOWN, 0.0
        
        # Tronquer si nécessaire
        if len(text) > ProcessingConfig.MAX_TEXT_LENGTH:
            text = text[:ProcessingConfig.MAX_TEXT_LENGTH]
        
        for attempt in range(retries):
            try:
                category, confidence = self._classify_once(text)
                
                # Validation
                if Categories.is_valid(category):
                    logger.info(f"Classification: {category} (confiance: {confidence:.2%})")
                    return category, confidence
                else:
                    logger.warning(f"Catégorie invalide retournée: {category}")
                    if attempt < retries - 1:
                        time.sleep(OllamaConfig.RETRY_DELAY)
                        continue
                    else:
                        return Categories.UNKNOWN, 0.0
            
            except Exception as e:
                logger.error(f"Erreur classification (tentative {attempt+1}/{retries}): {e}")
                if attempt < retries - 1:
                    delay = OllamaConfig.RETRY_DELAY * (2 ** attempt)  # Backoff exponentiel
                    logger.info(f"Nouvelle tentative dans {delay}s...")
                    time.sleep(delay)
                else:
                    logger.error("Toutes les tentatives échouées")
                    return Categories.UNKNOWN, 0.0
        
        return Categories.UNKNOWN, 0.0
    
    def _classify_once(self, text: str) -> Tuple[str, float]:
        """Effectuer une classification (une tentative)"""
        # Formater prompt
        prompt = CLASSIFICATION_PROMPT_TEMPLATE.format(text=text)
        
        # Appel Ollama
        start_time = time.time()
        
        response = self.client.generate(
            model=self.model,
            prompt=prompt,
            options={
                'temperature': OllamaConfig.TEMPERATURE,
                'num_predict': OllamaConfig.MAX_TOKENS,
            }
        )
        
        duration = time.time() - start_time
        logger.debug(f"Ollama répond en {duration:.2f}s")
        
        # Parser réponse
        response_text = response['response'].strip()
        category, confidence = self._parse_response(response_text)
        
        return category, confidence
    
    def _parse_response(self, response: str) -> Tuple[str, float]:
        """
        Parser la réponse d'Ollama
        
        Format attendu: CATÉGORIE|CONFIANCE
        Ex: SANTÉ|0.94
        """
        logger.debug(f"Réponse brute Ollama: {response[:100]}")
        
        # Pattern: CATÉGORIE|NOMBRE
        pattern = r'([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜŸÇ\s]+)\|(\d+\.?\d*)'
        match = re.search(pattern, response, re.IGNORECASE)
        
        if match:
            category = match.group(1).strip().upper()
            try:
                confidence = float(match.group(2))
                
                # Normaliser confiance entre 0 et 1
                if confidence > 1.0:
                    confidence = confidence / 100.0
                
                confidence = max(0.0, min(1.0, confidence))
                
                logger.debug(f"Parsé: {category} | {confidence}")
                return category, confidence
            
            except ValueError:
                logger.warning(f"Confiance invalide: {match.group(2)}")
        
        # Fallback: chercher juste la catégorie
        for cat in Categories.all():
            if cat in response.upper():
                logger.warning(f"Fallback: catégorie trouvée sans confiance: {cat}")
                return cat, 0.5  # Confiance moyenne par défaut
        
        logger.error(f"Impossible de parser: {response}")
        return Categories.UNKNOWN, 0.0
    
    def classify_batch(self, texts: list[str]) -> list[Tuple[str, float]]:
        """
        Classifier plusieurs documents
        
        Note: Ollama traite séquentiellement pour l'instant
        """
        results = []
        for i, text in enumerate(texts, 1):
            logger.info(f"Classification {i}/{len(texts)}")
            category, confidence = self.classify(text)
            results.append((category, confidence))
        
        return results
    
    def test_connection(self) -> bool:
        """Tester la connexion Ollama"""
        try:
            response = self.client.generate(
                model=self.model,
                prompt="Bonjour",
                options={'num_predict': 10}
            )
            logger.info("Test connexion Ollama: OK")
            return True
        except Exception as e:
            logger.error(f"Test connexion Ollama: ÉCHEC - {e}")
            return False
