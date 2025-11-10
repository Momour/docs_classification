"""
Interface Streamlit pour validation manuelle des documents
"""
import streamlit as st
from pathlib import Path
from PIL import Image
import fitz  # PyMuPDF
from datetime import datetime

from config import Paths, Categories, ConfidenceThresholds
from database import DocumentDatabase
from utils import move_document


# Configuration page
st.set_page_config(
    page_title="Validation Documents",
    page_icon="📄",
    layout="wide"
)


class ValidationUI:
    """Interface de validation"""
    
    def __init__(self):
        self.db = DocumentDatabase()
        
        # État session
        if 'current_index' not in st.session_state:
            st.session_state.current_index = 0
        if 'documents' not in st.session_state:
            st.session_state.documents = []
        if 'reload' not in st.session_state:
            st.session_state.reload = False
    
    def load_documents(self, confidence_threshold: float = ConfidenceThresholds.AUTO_VALIDATE):
        """Charger documents en attente"""
        docs = self.db.get_pending_validation(
            confidence_threshold=confidence_threshold,
            limit=None
        )
        st.session_state.documents = docs
        return docs
    
    def display_document_preview(self, doc_path: Path):
        """Afficher prévisualisation document"""
        if not doc_path.exists():
            st.error(f"Fichier introuvable: {doc_path}")
            return
        
        ext = doc_path.suffix.lower()
        
        try:
            if ext == '.pdf':
                self._preview_pdf(doc_path)
            elif ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                self._preview_image(doc_path)
            else:
                st.info(f"Prévisualisation non disponible pour {ext}")
                st.text(f"📄 {doc_path.name}")
        
        except Exception as e:
            st.error(f"Erreur prévisualisation: {e}")
    
    def _preview_pdf(self, pdf_path: Path):
        """Prévisualiser première page PDF"""
        doc = fitz.open(pdf_path)
        if len(doc) > 0:
            page = doc[0]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            st.image(img, caption=f"Page 1/{len(doc)}", use_container_width=True)
        doc.close()
    
    def _preview_image(self, img_path: Path):
        """Prévisualiser image"""
        img = Image.open(img_path)
        st.image(img, use_container_width=True)
    
    def validate_document(self, doc_id: int, final_category: str, 
                         validated_by: str, notes: str = ""):
        """Valider un document"""
        # Récupérer document
        docs = [d for d in st.session_state.documents if d['id'] == doc_id]
        if not docs:
            st.error("Document introuvable")
            return False
        
        doc = docs[0]
        current_path = Path(doc['filepath'])
        
        if not current_path.exists():
            st.error("Fichier introuvable")
            return False
        
        # Déplacer vers output
        destination = Paths.OUTPUT / final_category / current_path.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            move_document(current_path, destination)
            
            # Mettre à jour DB
            self.db.validate_document(
                doc_id=doc_id,
                validated_by=validated_by,
                final_category=final_category,
                notes=notes
            )
            
            return True
        
        except Exception as e:
            st.error(f"Erreur validation: {e}")
            return False
    
    def reject_document(self, doc_id: int, reason: str = ""):
        """Rejeter un document (retour processing)"""
        docs = [d for d in st.session_state.documents if d['id'] == doc_id]
        if not docs:
            return False
        
        doc = docs[0]
        current_path = Path(doc['filepath'])
        
        if current_path.exists():
            # Retour vers processing
            destination = Paths.PROCESSING / current_path.name
            move_document(current_path, destination)
            
            # Mettre à jour DB
            self.db.update_document(
                doc_id=doc_id,
                status="rejected",
                notes=reason
            )
            
            return True
        
        return False
    
    def run(self):
        """Lancer l'interface"""
        st.title("📄 Validation de Documents")
        
        # Sidebar - Filtres et stats
        with st.sidebar:
            st.header("Filtres")
            
            confidence_max = st.slider(
                "Confiance maximale",
                min_value=0.0,
                max_value=1.0,
                value=ConfidenceThresholds.AUTO_VALIDATE,
                step=0.05,
                help="Documents avec confiance inférieure à ce seuil"
            )
            
            if st.button("🔄 Recharger documents") or st.session_state.reload:
                with st.spinner("Chargement..."):
                    self.load_documents(confidence_max)
                st.session_state.reload = False
                st.success(f"{len(st.session_state.documents)} documents chargés")
            
            st.divider()
            
            # Statistiques
            stats = self.db.get_statistics()
            st.subheader("📊 Statistiques")
            st.metric("Total documents", stats.get('total', 0))
            st.metric("En attente", stats.get('pending_validation', 0))
            st.metric("Confiance moyenne", f"{stats.get('avg_confidence', 0):.1%}")
        
        # Charger documents si nécessaire
        if not st.session_state.documents:
            self.load_documents(confidence_max)
        
        docs = st.session_state.documents
        
        if not docs:
            st.info("✅ Aucun document en attente de validation!")
            return
        
        # Navigation
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col1:
            if st.button("⬅️ Précédent") and st.session_state.current_index > 0:
                st.session_state.current_index -= 1
                st.rerun()
        
        with col2:
            st.markdown(f"**Document {st.session_state.current_index + 1} / {len(docs)}**")
        
        with col3:
            if st.button("Suivant ➡️") and st.session_state.current_index < len(docs) - 1:
                st.session_state.current_index += 1
                st.rerun()
        
        st.divider()
        
        # Document actuel
        idx = st.session_state.current_index
        if idx >= len(docs):
            st.session_state.current_index = 0
            st.rerun()
            return
        
        doc = docs[idx]
        doc_path = Path(doc['filepath'])
        
        # Layout principal
        col_preview, col_details = st.columns([2, 1])
        
        with col_preview:
            st.subheader("Prévisualisation")
            self.display_document_preview(doc_path)
        
        with col_details:
            st.subheader("Informations")
            
            # Métadonnées
            st.text(f"📁 {doc['filename']}")
            st.text(f"📅 {datetime.fromisoformat(doc['timestamp']).strftime('%Y-%m-%d %H:%M')}")
            st.text(f"⏱️ {doc['processing_time_ms']}ms")
            
            # Catégorie prédite
            predicted_category = doc['category']
            confidence = doc['confidence']
            
            # Indicateur visuel confiance
            if confidence >= ConfidenceThresholds.AUTO_VALIDATE:
                color = "🟢"
            elif confidence >= ConfidenceThresholds.MEDIUM_PRIORITY:
                color = "🟡"
            else:
                color = "🔴"
            
            st.markdown(f"### Catégorie prédite")
            st.markdown(f"## {color} {predicted_category}")
            st.progress(confidence)
            st.caption(f"Confiance: {confidence:.1%}")
            
            st.divider()
            
            # Formulaire validation
            st.subheader("Validation")
            
            with st.form(key=f"validation_form_{doc['id']}"):
                final_category = st.selectbox(
                    "Catégorie finale",
                    options=Categories.all(),
                    index=Categories.all().index(predicted_category) if predicted_category in Categories.all() else 0
                )
                
                validated_by = st.text_input(
                    "Votre nom",
                    value=st.session_state.get('validator_name', ''),
                    help="Qui effectue la validation"
                )
                
                notes = st.text_area(
                    "Notes (optionnel)",
                    help="Remarques sur ce document"
                )
                
                col_approve, col_reject = st.columns(2)
                
                with col_approve:
                    approve = st.form_submit_button(
                        "✅ Approuver",
                        type="primary",
                        use_container_width=True
                    )
                
                with col_reject:
                    reject = st.form_submit_button(
                        "❌ Rejeter",
                        use_container_width=True
                    )
                
                if approve:
                    if not validated_by:
                        st.error("Veuillez entrer votre nom")
                    else:
                        st.session_state.validator_name = validated_by
                        
                        if self.validate_document(doc['id'], final_category, validated_by, notes):
                            st.success(f"✓ Document validé: {final_category}")
                            
                            # Passer au suivant
                            if st.session_state.current_index < len(docs) - 1:
                                st.session_state.current_index += 1
                            else:
                                st.session_state.current_index = 0
                            
                            st.session_state.reload = True
                            st.rerun()
                
                if reject:
                    if self.reject_document(doc['id'], notes):
                        st.warning("Document rejeté (retour processing)")
                        
                        if st.session_state.current_index < len(docs) - 1:
                            st.session_state.current_index += 1
                        else:
                            st.session_state.current_index = 0
                        
                        st.session_state.reload = True
                        st.rerun()


def main():
    """Point d'entrée"""
    ui = ValidationUI()
    ui.run()


if __name__ == "__main__":
    main()
