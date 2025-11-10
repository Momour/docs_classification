"""
Gestion de la base de données SQLite pour tracking des documents
"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
from loguru import logger

from config import Paths


class DocumentDatabase:
    """Gestionnaire de base de données pour documents"""
    
    def __init__(self, db_path: Path = Paths.DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialiser le schéma de la base de données"""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filepath TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    category TEXT,
                    confidence REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    retry_count INTEGER DEFAULT 0,
                    processing_time_ms INTEGER,
                    validated_by TEXT,
                    validation_timestamp DATETIME,
                    notes TEXT,
                    file_hash TEXT,
                    file_size INTEGER,
                    extraction_method TEXT,
                    UNIQUE(file_hash)
                )
            """)
            
            # Index pour requêtes fréquentes
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON documents(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON documents(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON documents(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_confidence ON documents(confidence)")
            
            conn.commit()
            logger.info(f"Base de données initialisée: {self.db_path}")
    
    @contextmanager
    def _get_connection(self):
        """Context manager pour connexion SQLite"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Résultats comme dictionnaires
        try:
            yield conn
        finally:
            conn.close()
    
    def add_document(self, filepath: Path, category: str, confidence: float,
                    status: str, processing_time_ms: int = None,
                    error_message: str = None, file_hash: str = None,
                    extraction_method: str = None) -> int:
        """Ajouter un document à la base de données"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO documents (
                    filepath, filename, category, confidence, status,
                    processing_time_ms, error_message, file_hash,
                    file_size, extraction_method
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(filepath),
                filepath.name,
                category,
                confidence,
                status,
                processing_time_ms,
                error_message,
                file_hash,
                filepath.stat().st_size if filepath.exists() else None,
                extraction_method
            ))
            conn.commit()
            doc_id = cursor.lastrowid
            logger.debug(f"Document ajouté DB: {filepath.name} (ID: {doc_id})")
            return doc_id
    
    def update_document(self, doc_id: int, **kwargs):
        """Mettre à jour un document"""
        if not kwargs:
            return
        
        set_clause = ", ".join(f"{key} = ?" for key in kwargs.keys())
        values = list(kwargs.values()) + [doc_id]
        
        with self._get_connection() as conn:
            conn.execute(f"""
                UPDATE documents SET {set_clause}
                WHERE id = ?
            """, values)
            conn.commit()
            logger.debug(f"Document mis à jour DB: ID {doc_id}")
    
    def validate_document(self, doc_id: int, validated_by: str,
                         final_category: str = None, notes: str = None):
        """Marquer un document comme validé"""
        update_data = {
            "status": "validated",
            "validated_by": validated_by,
            "validation_timestamp": datetime.now().isoformat()
        }
        if final_category:
            update_data["category"] = final_category
        if notes:
            update_data["notes"] = notes
        
        self.update_document(doc_id, **update_data)
        logger.info(f"Document validé: ID {doc_id} par {validated_by}")
    
    def get_pending_validation(self, confidence_threshold: float = 0.85,
                              limit: int = None) -> List[Dict[str, Any]]:
        """Récupérer documents en attente de validation"""
        query = """
            SELECT * FROM documents
            WHERE status = 'classified'
            AND confidence < ?
            ORDER BY confidence ASC, timestamp ASC
        """
        if limit:
            query += f" LIMIT {limit}"
        
        with self._get_connection() as conn:
            cursor = conn.execute(query, (confidence_threshold,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_by_hash(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """Récupérer document par hash (détection doublons)"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM documents WHERE file_hash = ?
            """, (file_hash,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_statistics(self) -> Dict[str, Any]:
        """Obtenir statistiques globales"""
        with self._get_connection() as conn:
            stats = {}
            
            # Total documents
            cursor = conn.execute("SELECT COUNT(*) FROM documents")
            stats['total'] = cursor.fetchone()[0]
            
            # Par statut
            cursor = conn.execute("""
                SELECT status, COUNT(*) as count
                FROM documents
                GROUP BY status
            """)
            stats['by_status'] = {row['status']: row['count'] for row in cursor}
            
            # Par catégorie
            cursor = conn.execute("""
                SELECT category, COUNT(*) as count
                FROM documents
                WHERE category IS NOT NULL
                GROUP BY category
            """)
            stats['by_category'] = {row['category']: row['count'] for row in cursor}
            
            # Confiance moyenne
            cursor = conn.execute("""
                SELECT AVG(confidence) as avg_confidence
                FROM documents
                WHERE confidence IS NOT NULL
            """)
            stats['avg_confidence'] = cursor.fetchone()['avg_confidence'] or 0.0
            
            # En attente validation
            cursor = conn.execute("""
                SELECT COUNT(*) FROM documents
                WHERE status = 'classified' AND confidence < 0.85
            """)
            stats['pending_validation'] = cursor.fetchone()[0]
            
            # Temps de traitement moyen
            cursor = conn.execute("""
                SELECT AVG(processing_time_ms) as avg_time
                FROM documents
                WHERE processing_time_ms IS NOT NULL
            """)
            stats['avg_processing_time_ms'] = cursor.fetchone()['avg_time'] or 0.0
            
            return stats
    
    def get_failed_documents(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Récupérer documents en échec"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM documents
                WHERE status = 'failed'
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def increment_retry(self, doc_id: int):
        """Incrémenter compteur de retry"""
        with self._get_connection() as conn:
            conn.execute("""
                UPDATE documents SET retry_count = retry_count + 1
                WHERE id = ?
            """, (doc_id,))
            conn.commit()
    
    def search_documents(self, category: str = None, status: str = None,
                        min_confidence: float = None, max_confidence: float = None,
                        limit: int = 100) -> List[Dict[str, Any]]:
        """Recherche avancée de documents"""
        conditions = []
        params = []
        
        if category:
            conditions.append("category = ?")
            params.append(category)
        
        if status:
            conditions.append("status = ?")
            params.append(status)
        
        if min_confidence is not None:
            conditions.append("confidence >= ?")
            params.append(min_confidence)
        
        if max_confidence is not None:
            conditions.append("confidence <= ?")
            params.append(max_confidence)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"""
            SELECT * FROM documents
            WHERE {where_clause}
            ORDER BY timestamp DESC
            LIMIT ?
        """
        params.append(limit)
        
        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
