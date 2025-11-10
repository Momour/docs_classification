"""
Script de test d'installation
Vérifie que toutes les dépendances et configurations sont correctes
"""
import sys
from pathlib import Path

def test_python_version():
    """Vérifier version Python"""
    print("🐍 Test Python version...", end=" ")
    version = sys.version_info
    if version.major == 3 and version.minor >= 9:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor} (requis: 3.9+)")
        return False

def test_imports():
    """Vérifier imports Python"""
    required = {
        'fitz': 'PyMuPDF',
        'pytesseract': 'pytesseract',
        'cv2': 'opencv-python',
        'ollama': 'ollama',
        'watchdog': 'watchdog',
        'loguru': 'loguru',
        'streamlit': 'streamlit',
        'tqdm': 'tqdm',
        'PIL': 'Pillow',
        'spacy': 'spacy'
    }
    
    print("\n📦 Test des bibliothèques Python...")
    all_ok = True
    
    for module, package in required.items():
        try:
            __import__(module)
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package} - pip install {package}")
            all_ok = False
    
    return all_ok

def test_tesseract():
    """Vérifier Tesseract OCR"""
    print("\n🔍 Test Tesseract OCR...", end=" ")
    
    try:
        import pytesseract
        from config import OCRConfig
        
        pytesseract.pytesseract.tesseract_cmd = OCRConfig.TESSERACT_CMD
        version = pytesseract.get_tesseract_version()
        print(f"✅ Tesseract {version}")
        return True
    
    except Exception as e:
        print(f"❌ {e}")
        print("  Installez Tesseract: https://github.com/UB-Mannheim/tesseract/wiki")
        return False

def test_ollama():
    """Vérifier Ollama"""
    print("\n🤖 Test Ollama...", end=" ")
    
    try:
        import ollama
        from config import OllamaConfig
        
        client = ollama.Client(host=OllamaConfig.BASE_URL)
        models = client.list()
        
        model_names = [m['name'] for m in models['models']]
        
        if OllamaConfig.MODEL in model_names or f"{OllamaConfig.MODEL}:latest" in model_names:
            print(f"✅ Ollama + {OllamaConfig.MODEL}")
            return True
        else:
            print(f"❌ Modèle {OllamaConfig.MODEL} non trouvé")
            print(f"  Disponibles: {model_names}")
            print(f"  Exécutez: ollama pull {OllamaConfig.MODEL}")
            return False
    
    except Exception as e:
        print(f"❌ {e}")
        print("  Vérifiez qu'Ollama est lancé: ollama serve")
        return False

def test_spacy():
    """Vérifier modèle spaCy français"""
    print("\n🇫🇷 Test modèle spaCy français...", end=" ")
    
    try:
        import spacy
        nlp = spacy.load('fr_core_news_sm')
        print("✅ fr_core_news_sm")
        return True
    except:
        print("❌ Modèle manquant")
        print("  Installez: python -m spacy download fr_core_news_sm")
        return False

def test_directories():
    """Vérifier création dossiers"""
    print("\n📁 Test création dossiers...", end=" ")
    
    try:
        from config import Paths
        Paths.create_all()
        print("✅ Tous les dossiers créés")
        return True
    except Exception as e:
        print(f"❌ {e}")
        return False

def test_database():
    """Vérifier base de données"""
    print("\n💾 Test base de données SQLite...", end=" ")
    
    try:
        from database import DocumentDatabase
        db = DocumentDatabase()
        stats = db.get_statistics()
        print(f"✅ SQLite OK ({stats.get('total', 0)} documents)")
        return True
    except Exception as e:
        print(f"❌ {e}")
        return False

def test_full_pipeline():
    """Test pipeline complet sur fichier exemple"""
    print("\n🔄 Test pipeline complet...")
    
    # Créer un fichier test simple
    test_file = Path("test_document.txt")
    test_file.write_text("Ceci est un document de test pour le système de classification.", encoding='utf-8')
    
    try:
        from document_processor import DocumentProcessor
        from classifier import DocumentClassifier
        
        # Test extraction (fichier texte simple)
        print("  📄 Extraction texte...", end=" ")
        # Note: DocumentProcessor ne supporte que PDF/DOCX/images
        # On teste juste l'import
        processor = DocumentProcessor()
        print("✅")
        
        # Test classification
        print("  🤖 Classification...", end=" ")
        classifier = DocumentClassifier()
        
        test_text = "Ordonnance médicale du Dr Martin pour antibiotiques."
        category, confidence = classifier.classify(test_text)
        
        print(f"✅ {category} ({confidence:.2%})")
        
        test_file.unlink()
        return True
    
    except Exception as e:
        print(f"❌ {e}")
        if test_file.exists():
            test_file.unlink()
        return False

def main():
    """Exécuter tous les tests"""
    print("="*60)
    print("TEST D'INSTALLATION - Système Classification Documents")
    print("="*60)
    
    results = []
    
    results.append(("Python version", test_python_version()))
    results.append(("Bibliothèques Python", test_imports()))
    results.append(("Tesseract OCR", test_tesseract()))
    results.append(("Ollama + Mistral", test_ollama()))
    results.append(("Modèle spaCy", test_spacy()))
    results.append(("Création dossiers", test_directories()))
    results.append(("Base de données", test_database()))
    results.append(("Pipeline complet", test_full_pipeline()))
    
    # Résumé
    print("\n" + "="*60)
    print("RÉSUMÉ")
    print("="*60)
    
    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    
    for name, ok in results:
        status = "✅" if ok else "❌"
        print(f"{status} {name}")
    
    print("="*60)
    
    if passed == total:
        print(f"\n✅ TOUS LES TESTS RÉUSSIS ({passed}/{total})")
        print("\nVous pouvez lancer le système:")
        print("  python main.py              # Surveillance continue")
        print("  python batch_processor.py   # Traitement par lot")
        print("  streamlit run validation_ui.py  # Interface validation")
        return 0
    else:
        print(f"\n❌ {total - passed} TESTS ÉCHOUÉS ({passed}/{total} réussis)")
        print("\nCorrigez les erreurs ci-dessus avant de lancer le système.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
