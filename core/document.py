"""Document processing — pdfplumber primary, PyPDFLoader fallback, OCR last resort"""

import os
import tempfile
import subprocess
import sys
import shutil
import streamlit as st

# ── Disable ChromaDB telemetry ───────────────────────────────────────────────
os.environ['CHROMA_TELEMETRY_ENABLED'] = 'false'
os.environ['ANONYMIZED_TELEMETRY'] = 'false'

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.documents import Document
from core.agent import init_embeddings

# ── Auto-install pdfplumber if missing ───────────────────────────────────────
try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "pdfplumber", "--quiet"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        import pdfplumber
        PDFPLUMBER_AVAILABLE = True
    except Exception:
        PDFPLUMBER_AVAILABLE = False

# ── Optional OCR ─────────────────────────────────────────────────────────────
try:
    from PIL import Image
    import pytesseract
    from pdf2image import convert_from_path
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False


# ─────────────────────────────────────────────────────────────────────────────
# PDF extraction
# ─────────────────────────────────────────────────────────────────────────────

def _extract_pdf_pdfplumber(file_path: str, filename: str) -> list:
    if not PDFPLUMBER_AVAILABLE:
        return []
    try:
        docs = []
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                for table in (page.extract_tables() or []):
                    for row in table:
                        if row:
                            text += "\n" + " | ".join(str(c) for c in row if c)
                if text.strip():
                    docs.append(Document(
                        page_content=text.strip(),
                        metadata={"source": filename, "file_type": "pdf",
                                  "page": i + 1, "extraction_method": "pdfplumber"},
                    ))
        return docs
    except Exception as e:
        st.warning(f"pdfplumber failed: {e}")
        return []


def _extract_pdf_pypdf(file_path: str, filename: str) -> list:
    try:
        from langchain_community.document_loaders import PyPDFLoader
        loader = PyPDFLoader(file_path)
        docs = loader.load()
        for doc in docs:
            doc.metadata.update({"source": filename, "file_type": "pdf",
                                  "extraction_method": "pypdf"})
        return docs
    except Exception as e:
        st.warning(f"PyPDFLoader failed: {e}")
        return []


def _extract_pdf_ocr(file_path: str, filename: str) -> list:
    if not OCR_AVAILABLE:
        return []
    try:
        st.info("Attempting OCR for scanned PDF…")
        images = convert_from_path(file_path, dpi=200)
        full_text = ""
        for i, img in enumerate(images):
            full_text += f"\n--- Page {i+1} ---\n{pytesseract.image_to_string(img)}\n"
        if full_text.strip():
            return [Document(
                page_content=full_text.strip(),
                metadata={"source": filename, "file_type": "pdf",
                          "extraction_method": "ocr"},
            )]
    except Exception as e:
        st.error(f"OCR error: {e}")
    return []


def process_pdf_file(file_path: str, filename: str) -> list:
    """Try pdfplumber → PyPDFLoader → OCR until enough text is extracted."""
    MIN_CHARS = 50
    for extractor in (_extract_pdf_pdfplumber, _extract_pdf_pypdf, _extract_pdf_ocr):
        docs = extractor(file_path, filename)
        total = sum(len(d.page_content) for d in docs)
        if docs and total >= MIN_CHARS:
            method = docs[0].metadata.get("extraction_method", "?")
            st.success(f"✅ Extracted {total:,} characters via {method}")
            return docs
    return []


# ─────────────────────────────────────────────────────────────────────────────
# TXT extraction
# ─────────────────────────────────────────────────────────────────────────────

def process_txt_file(file_path: str, filename: str) -> list:
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            from langchain_community.document_loaders import TextLoader
            docs = TextLoader(file_path, encoding=enc).load()
            for doc in docs:
                doc.metadata.update({"source": filename, "file_type": "txt"})
            return docs
        except UnicodeDecodeError:
            continue
        except Exception as e:
            st.error(f"Error reading text file: {e}")
            return []
    st.error("Could not decode text file (tried utf-8, latin-1, cp1252)")
    return []


# ─────────────────────────────────────────────────────────────────────────────
# Chunking
# ─────────────────────────────────────────────────────────────────────────────

def chunk_documents(documents: list, chunk_size: int = 600, chunk_overlap: int = 80) -> list:
    if not documents:
        return []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap,
        length_function=len, separators=["\n\n", "\n", " ", ""],
    )
    return splitter.split_documents(documents)


# ─────────────────────────────────────────────────────────────────────────────
# Vector Store with Dimension Mismatch Handling
# ─────────────────────────────────────────────────────────────────────────────

def create_vector_store(chunks: list, persist_directory: str = "./chroma_db"):
    """
    Create a Chroma vector store from document chunks.
    Automatically handles dimension mismatches by clearing old database.
    """
    if not chunks:
        return None
    
    try:
        embeddings = init_embeddings()
        
        # Check if existing DB has different dimensions
        if os.path.exists(persist_directory):
            try:
                # Try loading existing collection
                existing_store = Chroma(
                    persist_directory=persist_directory,
                    embedding_function=embeddings,
                )
                
                # Test if dimensions match by trying a simple query
                try:
                    existing_store.similarity_search("test", k=1)
                except Exception as dim_error:
                    if "dimensionality" in str(dim_error).lower() or "dimension" in str(dim_error).lower():
                        st.warning(f"⚠️ Dimension mismatch detected. Clearing old database...")
                        shutil.rmtree(persist_directory)
                        st.info("Old database cleared. Creating new one with current embedding dimensions.")
            except Exception:
                # If we can't load it, it's safer to start fresh
                st.warning("Existing database incompatible. Creating fresh database.")
                shutil.rmtree(persist_directory)
        
        # Create new vector store
        vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory=persist_directory,
        )
        
        return vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 5}
        )
        
    except Exception as e:
        error_msg = str(e)
        if "dimension" in error_msg.lower() or "dimensionality" in error_msg.lower():
            st.error(f"""
            **Embedding dimension mismatch detected.**
            
            This happens when switching between different embedding models.
            
            **Quick Fix:**
            1. Delete the old database: `rm -rf {persist_directory}`
            2. Process your document again
            
            Or click below to clear automatically:
            """)
            
            if st.button("🗑 Clear Database & Retry"):
                clear_document_cache()
                st.rerun()
        else:
            st.error(f"Failed to create vector store: {e}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────────────

def process_document(uploaded_file):
    """
    Process an uploaded PDF or TXT and return (retriever, num_chunks, filename, error).
    """
    if uploaded_file is None:
        return None, 0, None, "No file provided"

    suffix = os.path.splitext(uploaded_file.name)[1].lower()
    tmp_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        if suffix == ".txt":
            documents = process_txt_file(tmp_path, uploaded_file.name)
        elif suffix == ".pdf":
            documents = process_pdf_file(tmp_path, uploaded_file.name)
        else:
            return None, 0, None, f"Unsupported file type: {suffix}"

        if not documents:
            return None, 0, uploaded_file.name, (
                "Could not extract text. "
                + ("Install pytesseract + pdf2image for scanned PDF support."
                   if not OCR_AVAILABLE else "PDF may be corrupted or empty.")
            )

        total_text = "".join(d.page_content for d in documents)
        if len(total_text.strip()) < 50:
            return None, 0, uploaded_file.name, (
                f"Extracted text too short ({len(total_text.strip())} chars). "
                "PDF may be image-only — enable OCR support."
            )

        chunks = chunk_documents(documents)
        retriever = create_vector_store(chunks) if chunks else None

        if retriever is None:
            return None, 0, uploaded_file.name, "Failed to create vector store"

        return retriever, len(chunks), uploaded_file.name, None

    except Exception as e:
        return None, 0, None, f"Processing error: {e}"

    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


def clear_document_cache():
    """Clear the Chroma DB cache"""
    try:
        if os.path.exists("./chroma_db"):
            shutil.rmtree("./chroma_db")
            st.success("✅ Database cleared successfully!")
            return True
        else:
            st.info("No database to clear.")
            return True
    except Exception as e:
        st.error(f"Failed to clear cache: {e}")
    return False