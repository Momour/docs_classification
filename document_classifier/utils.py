"""
Fonctions utilitaires
"""
import hashlib
import shutil
from pathlib import Path
from typing import Optional
from loguru import logger


def calculate_file_hash(filepath: Path, algorithm: str = 'sha256') -> str:
    """
    Calculer hash d'un fichier
    
    Args:
        filepath: Chemin du fichier
        algorithm: Algorithme de hash (md5, sha256, etc.)
    
    Returns:
        Hash hexadécimal
    """
    hasher = hashlib.new(algorithm)
    
    with open(filepath, 'rb') as f:
        while chunk := f.read(65536):  # Lecture par blocs de 64KB
            hasher.update(chunk)
    
    return hasher.hexdigest()


def quick_hash(filepath: Path, blocksize: int = 8192) -> str:
    """
    Hash rapide (premiers 8KB seulement)
    
    Utile pour pré-filtrage de doublons
    """
    hasher = hashlib.md5()
    
    with open(filepath, 'rb') as f:
        hasher.update(f.read(blocksize))
    
    return hasher.hexdigest()


def move_document(source: Path, destination: Path) -> Path:
    """
    Déplacer un document avec gestion d'erreurs
    
    Args:
        source: Fichier source
        destination: Destination
    
    Returns:
        Chemin final
    """
    try:
        # Créer dossier destination si nécessaire
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        # Gérer les conflits de noms
        if destination.exists():
            stem = destination.stem
            suffix = destination.suffix
            counter = 1
            while destination.exists():
                destination = destination.parent / f"{stem}_{counter}{suffix}"
                counter += 1
            logger.warning(f"Conflit nom: renommé en {destination.name}")
        
        # Déplacer
        shutil.move(str(source), str(destination))
        logger.debug(f"Déplacé: {source.name} → {destination}")
        
        return destination
    
    except Exception as e:
        logger.error(f"Erreur déplacement {source.name}: {e}")
        raise


def copy_document(source: Path, destination: Path) -> Path:
    """
    Copier un document
    
    Args:
        source: Fichier source
        destination: Destination
    
    Returns:
        Chemin copie
    """
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        # Gérer conflits
        if destination.exists():
            stem = destination.stem
            suffix = destination.suffix
            counter = 1
            while destination.exists():
                destination = destination.parent / f"{stem}_{counter}{suffix}"
                counter += 1
        
        shutil.copy2(str(source), str(destination))
        logger.debug(f"Copié: {source.name} → {destination}")
        
        return destination
    
    except Exception as e:
        logger.error(f"Erreur copie {source.name}: {e}")
        raise


def format_file_size(size_bytes: int) -> str:
    """
    Formater taille de fichier lisible
    
    Args:
        size_bytes: Taille en bytes
    
    Returns:
        String formaté (ex: "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def sanitize_filename(filename: str) -> str:
    """
    Nettoyer nom de fichier (caractères invalides)
    
    Args:
        filename: Nom de fichier original
    
    Returns:
        Nom nettoyé
    """
    # Caractères interdits Windows
    invalid_chars = '<>:"/\\|?*'
    
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limiter longueur
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        name = name[:250]
        filename = f"{name}.{ext}" if ext else name
    
    return filename


def get_safe_filename(filepath: Path) -> str:
    """
    Obtenir nom de fichier sûr depuis path
    
    Args:
        filepath: Chemin complet
    
    Returns:
        Nom de fichier nettoyé
    """
    return sanitize_filename(filepath.name)


def find_duplicates_by_hash(directory: Path) -> dict[str, list[Path]]:
    """
    Trouver fichiers dupliqués dans un dossier par hash
    
    Args:
        directory: Dossier à analyser
    
    Returns:
        Dictionnaire {hash: [liste de fichiers]}
    """
    from collections import defaultdict
    
    hashes = defaultdict(list)
    
    for filepath in directory.rglob('*'):
        if filepath.is_file():
            file_hash = calculate_file_hash(filepath)
            hashes[file_hash].append(filepath)
    
    # Retourner seulement les doublons (>1 fichier)
    return {h: files for h, files in hashes.items() if len(files) > 1}


def cleanup_empty_dirs(root: Path):
    """
    Supprimer dossiers vides récursivement
    
    Args:
        root: Dossier racine
    """
    for dirpath in sorted(root.rglob('*'), reverse=True):
        if dirpath.is_dir() and not any(dirpath.iterdir()):
            logger.debug(f"Suppression dossier vide: {dirpath}")
            dirpath.rmdir()
