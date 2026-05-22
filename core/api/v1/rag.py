# -*- coding: utf-8 -*-
import os
import logging
import re
import sys
import io
from pathlib import Path
from typing import Any, List, Tuple

import chromadb
from chromadb.utils import embedding_functions

from klav_music import settings

try:
    import tiktoken
except ImportError:
    tiktoken = None

logger = logging.getLogger(__name__)

# Configure UTF-8 encoding for logging on Windows
def _configure_utf8_logging():
    """Configure all logging handlers to use UTF-8 encoding."""
    for handler in logging.root.handlers + logger.handlers:
        if isinstance(handler, logging.StreamHandler):
            try:
                # For Python 3.7+, use the newer method
                if hasattr(handler.stream, 'reconfigure'):
                    handler.stream.reconfigure(encoding='utf-8', errors='replace')
                elif hasattr(handler, 'setFormatter'):
                    # Add UTF-8 aware formatter
                    pass
            except Exception:
                pass
    
    # Also configure stderr/stdout
    if sys.stdout and sys.stdout.encoding != 'utf-8':
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        except Exception:
            pass
    if sys.stderr and sys.stderr.encoding != 'utf-8':
        try:
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
        except Exception:
            pass

_configure_utf8_logging()

def _safe_log(msg: str) -> str:
    """Safely encode log message for Windows console with UTF-8 fallback."""
    if not isinstance(msg, str):
        msg = str(msg)
    try:
        # First try direct encoding
        msg.encode('utf-8')
        return msg
    except (UnicodeEncodeError, AttributeError):
        pass
    
    try:
        # Fallback: encode with replace error handler
        return msg.encode('utf-8', errors='replace').decode('utf-8', errors='replace')
    except Exception:
        pass
    
    try:
        # Last resort: encode with ignore error handler
        return msg.encode('utf-8', errors='ignore').decode('utf-8')
    except Exception:
        return str(msg)



# =========================
# CONFIG
# =========================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", settings.OPENAI_API_KEY)
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", str(Path(settings.BASE_DIR) / "chroma_db"))

EMBED_MODEL = "text-embedding-3-small"

COLLECTIONS = {
    "story": "story",
    "opinion": "opinion",
    "scenario": "scenario",
    "people": "people",
}

CHUNK_SIZE = 400
MAX_CHUNK_TOKENS = 400
MAX_CONTENT_TOKENS = 380
CHUNK_OVERLAP_TOKENS = 50
TOP_K = 3

# Token counter
_token_encoder = None

def _get_token_encoder():
    global _token_encoder
    if _token_encoder is None:
        if tiktoken is None:
            return None
        _token_encoder = tiktoken.get_encoding("cl100k_base")
    return _token_encoder

def _count_tokens(text: str) -> int:
    """Count tokens with tiktoken when available, otherwise use a conservative fallback."""
    encoder = _get_token_encoder()
    if encoder is not None:
        return len(encoder.encode(text))
    return len(re.findall(r"\w+|[^\w\s]", text or "", flags=re.UNICODE))


def _join_fallback_tokens(tokens: List[str]) -> str:
    chunk = " ".join(tokens)
    return re.sub(r"\s+([.,!?;:])", r"\1", chunk).strip()


def _take_last_tokens(text: str, token_count: int = CHUNK_OVERLAP_TOKENS) -> str:
    """Return the final token_count tokens from text for chunk overlap."""
    if token_count <= 0 or not text:
        return ""

    encoder = _get_token_encoder()
    if encoder is not None:
        token_ids = encoder.encode(text)
        return encoder.decode(token_ids[-token_count:]).strip()

    tokens = re.findall(r"\w+|[^\w\s]", text or "", flags=re.UNICODE)
    return _join_fallback_tokens(tokens[-token_count:])


def _split_to_token_limit(
    text: str,
    max_tokens: int = MAX_CONTENT_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> List[str]:
    """Last-resort split for very long sentence-like units with token overlap."""
    if _count_tokens(text) <= max_tokens:
        return [text.strip()] if text.strip() else []

    step = max(1, max_tokens - max(0, overlap_tokens))

    encoder = _get_token_encoder()
    if encoder is not None:
        token_ids = encoder.encode(text)
        return [
            encoder.decode(token_ids[i : i + max_tokens]).strip()
            for i in range(0, len(token_ids), step)
            if encoder.decode(token_ids[i : i + max_tokens]).strip()
        ]

    tokens = re.findall(r"\w+|[^\w\s]", text or "", flags=re.UNICODE)
    chunks: List[str] = []
    for i in range(0, len(tokens), step):
        chunk = _join_fallback_tokens(tokens[i : i + max_tokens])
        if chunk:
            chunks.append(chunk)
    return chunks

# =========================
# EMBEDDING FUNCTION
# =========================
_openai_ef = embedding_functions.OpenAIEmbeddingFunction(
    api_key=OPENAI_API_KEY,
    model_name=EMBED_MODEL,
)

_chroma_client: Any = None
_collection_cache: dict[str, chromadb.Collection] = {}


# =========================
# CLIENT / COLLECTION
# =========================
def _get_client():
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    return _chroma_client


def _get_collection(name: str) -> chromadb.Collection:
    global _collection_cache

    if name not in _collection_cache:
        _collection_cache[name] = _get_client().get_or_create_collection(
            name=name,
            embedding_function=_openai_ef,
            metadata={"hnsw:space": "cosine"},
        )

    return _collection_cache[name]


def reset_all_collections():
    client = _get_client()

    for name in COLLECTIONS.values():
        try:
            client.delete_collection(name)
        except Exception:
            pass

    _collection_cache.clear()
    logger.info(_safe_log("All Chroma collections reset."))


# =========================
# TEXT PROCESSING
# =========================
def _normalize_text(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_paragraphs(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def _split_sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


# =========================
# CLASSIFICATION
# =========================
def _classify_chunk(text: str) -> str:
    """Classify chunk based on keywords and content patterns."""
    t = text.lower()
    
    # Scenario: fan/fan interactions with klav
    if ("fan:" in t or "fan " in t) and ("klav:" in t or "klav " in t):
        return "scenario"
    
    # Opinion: feelings, judgments, perspectives
    opinion_keywords = ["think", "feel", "believe", "love", "hate", "respect", "overrated", 
                        "underrated", "amazing", "terrible", "bad", "good", "best", "worst", 
                        "prefer", "dislike", "opinion", "my view", "i think", "in my"]
    if any(kw in t for kw in opinion_keywords):
        return "opinion"
    
    # Story: personal history, biography, experiences
    story_keywords = ["story", "happened", "happened to me", "when i", "childhood", "grew up",
                      "mother", "father", "parent", "family", "born", "young", "years old",
                      "remember", "first time", "back then", "used to", "experience", "went through"]
    if any(kw in t for kw in story_keywords):
        return "story"
    
    # People: mentions of specific people
    people_keywords = ["my friend", "my brother", "my sister", "my mom", "my dad",
                       "my mother", "my father", "my partner", "my wife", "my husband",
                       "my girlfriend", "my boyfriend", "someone", "he", "she", "they"]
    if any(kw in t for kw in people_keywords) and len(t.split()) > 10:
        return "people"
    
    # Default to story if unclear
    return "story"


# =========================
# SMART CHUNKING
# =========================
def _split_large_unit(text: str, overlap_tokens: int = CHUNK_OVERLAP_TOKENS) -> List[str]:
    """Split text into token-limited chunks with optional overlap."""
    sentences = _split_sentences(text)
    
    if not sentences:
        return []

    chunks = []
    current = ""

    for s in sentences:
        s_tokens = _count_tokens(s)
        
        # Single sentence too large - forcefully split it
        if s_tokens > MAX_CONTENT_TOKENS:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_to_token_limit(s, overlap_tokens=overlap_tokens))
            continue

        candidate = f"{current} {s}".strip()
        candidate_tokens = _count_tokens(candidate)
        
        # Candidate exceeds limit - save current and start new
        if candidate_tokens > MAX_CONTENT_TOKENS:
            if current:
                chunks.append(current)
                overlap = _take_last_tokens(current, overlap_tokens)
                overlapped_candidate = f"{overlap} {s}".strip()
                current = (
                    overlapped_candidate
                    if _count_tokens(overlapped_candidate) <= MAX_CONTENT_TOKENS
                    else s
                )
            else:
                current = s
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def _smart_chunk(text: str) -> List[Tuple[str, str]]:
    """Smart chunking with consistent token-based splitting and re-classification."""
    paragraphs = _split_paragraphs(text)
    chunks: List[Tuple[str, str]] = []

    for p in paragraphs:
        p_tokens = _count_tokens(p)
        
        # Paragraph fits within token limit
        if p_tokens <= MAX_CONTENT_TOKENS:
            chunk_type = _classify_chunk(p)
            chunks.append((p, chunk_type))
        else:
            # Split paragraph into smaller chunks
            sub_chunks = _split_large_unit(p)
            for sub in sub_chunks:
                if sub.strip():
                    # Re-classify each sub-chunk independently
                    chunk_type = _classify_chunk(sub)
                    chunks.append((sub, chunk_type))

    return chunks


# =========================
# FORMAT DOCUMENT
# =========================
def _format_chunk(chunk: str, chunk_type: str) -> str:
    """Format chunk for storage. Type is stored as metadata, not in document."""
    return chunk.strip()


# =========================
# BUILD DOCUMENTS
# =========================
def _build_documents_from_database():
    from superadmin.models import PersonalDetails

    collections_data = {
        "story": [],
        "opinion": [],
        "scenario": [],
        "people": [],
    }

    details = PersonalDetails.objects.select_related("artist")

    for detail in details:
        text = _normalize_text(detail.details)
        if not text:
            continue

        chunks = _smart_chunk(text)

        for idx, (chunk, chunk_type) in enumerate(chunks):
            formatted = _format_chunk(chunk, chunk_type)

            collections_data[chunk_type].append(
                (
                    formatted,
                    f"{chunk_type}_{detail.id}_{idx}",
                    {
                        "type": chunk_type,
                        "detail_id": str(detail.id),
                    },
                )
            )

    return collections_data


# =========================
# INDEXING (FULL REPLACEMENT)
# =========================
def index_personal_details():
    data = _build_documents_from_database()

    reset_all_collections()

    for ctype, items in data.items():
        if not items:
            continue

        collection = _get_collection(COLLECTIONS[ctype])
        
        # Filter out items with documents that exceed token limit
        valid_items = []
        skipped_count = 0
        
        for doc, doc_id, metadata in items:
            token_count = _count_tokens(doc)
            if token_count > MAX_CHUNK_TOKENS:
                logger.warning(_safe_log(f"Skipping document {doc_id}: {token_count} tokens exceeds limit of {MAX_CHUNK_TOKENS}"))
                skipped_count += 1
            else:
                valid_items.append((doc, doc_id, metadata))
        
        if not valid_items:
            logger.info(_safe_log(f"{ctype}: All {len(items)} items exceeded token limit, skipping collection"))
            continue

        try:
            collection.add(
                documents=[i[0] for i in valid_items],
                ids=[i[1] for i in valid_items],
                metadatas=[i[2] for i in valid_items],
            )

            logger.info(_safe_log(f"{ctype}: {len(valid_items)} chunks indexed (skipped {skipped_count})"))
        except Exception as e:
            logger.error(_safe_log(f"Error indexing {ctype}: {str(e)}"))
            raise

    return True


def rebuild_and_reindex():
    """Rebuild and reindex all personal details in the vector database."""
    return index_personal_details()


# =========================
# INTENT DETECTION
# =========================
def _detect_intent(query: str) -> str:
    """Detect intent with pattern matching. Returns preferred collection or None for multi-search."""
    q = query.lower()
    
    # Strong indicators for specific intents
    if any(x in q for x in ["feel", "lost", "sad", "advice", "help me", "i'm struggling", "i feel"]):
        return "scenario"
    
    if any(x in q for x in ["what do you think", "your opinion", "you think", "opinions on", "what's your take"]):
        return "opinion"
    
    if any(x in q for x in ["tell me about", "story", "background", "how did you", "where were you"]):
        return "story"
    
    if any(x in q for x in ["who is", "tell me about", "friend", "family", "brother", "sister", "mother", "father"]):
        return "people"
    
    # Default: None means search all collections
    return None


# =========================
# QUERY
# =========================
def query_personal_details(prompt: str, top_k: int = TOP_K):
    """
    Query personal details across ALL collections and return the best matching chunks.
    Always searches all collections regardless of detected intent to ensure optimal results.
    """
    if not prompt:
        return None, None

    intent = _detect_intent(prompt)
    
    logger.info(_safe_log(f"Query prompt: {prompt}"))
    logger.info(_safe_log(f"Detected intent: {intent}"))
    logger.info(_safe_log(f"Searching across all {len(COLLECTIONS)} collections for best matches..."))

    all_results = []
    
    # Always search ALL collections to find the best matching chunks
    for ctype in COLLECTIONS.keys():
        try:
            collection = _get_collection(COLLECTIONS[ctype])
            
            if collection.count() == 0:
                logger.debug(_safe_log(f"Collection '{ctype}' is empty"))
                continue

            results = collection.query(
                query_texts=[prompt],
                n_results=min(top_k, collection.count()),
                include=["documents", "distances", "metadatas"],
            )
            
            docs = results.get("documents", [[]])[0]
            distances = results.get("distances", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            
            # Add results with collection type
            for doc, dist, meta in zip(docs, distances, metadatas):
                all_results.append((doc, dist, meta, ctype))
                logger.debug(_safe_log(f"  Found [{ctype}] distance={dist:.4f}"))
                
        except Exception as exc:
            logger.error(_safe_log(f"ChromaDB query failed for collection '{ctype}': {exc}"))
            continue

    if not all_results:
        logger.warning(_safe_log(f"No chunks retrieved for prompt: {prompt}"))
        return None, None

    # Sort by distance (lower is better) and take top_k BEST matches from any collection
    all_results.sort(key=lambda x: x[1])
    all_results = all_results[:top_k]

    docs = [r[0] for r in all_results]
    distances = [r[1] for r in all_results]
    metadatas = [r[2] for r in all_results]
    collection_types = [r[3] for r in all_results]

    logger.info(_safe_log(f"Retrieved {len(docs)} best chunks from all collections:"))
    for i, (doc, distance, metadata, ctype) in enumerate(zip(docs, distances, metadatas, collection_types), 1):
        preview = doc.replace("\n", " ")
        logger.info(_safe_log(f"  Chunk {i} [{ctype.upper()}] (distance: {distance:.4f}): {preview}..."))
        logger.debug(_safe_log(f"    Metadata: {metadata}"))

    context = "\n\n---\n\n".join(docs)
    best_score = distances[0] if distances else None
    
    logger.info(_safe_log(f"Final context length: {len(context)} chars, best score: {best_score:.4f}"))
    return context.strip(), best_score


# =========================
# UTIL
# =========================
def reset_chroma_cache():
    global _chroma_client, _collection_cache
    _chroma_client = None
    _collection_cache = {}
