from pathlib import Path
from typing import List, Any
from langchain_community.document_loaders import PyMuPDFLoader
# from langchain_community.document_loaders import PyPDFLoader, TextLoader, CSVLoader
# from langchain_community.document_loaders import Docx2txtLoader
# from langchain_community.document_loaders.excel import UnstructuredExcelLoader
# from langchain_community.document_loaders import JSONLoader


def load_all_documents(data_dir: str) -> List[Any]:
    """
    Load all supported files from the data directory and convert to LangChain document structure
    Supported: PDF, TXT, CSV, Excel, Word, JSON
    """

    # Use project root data folder
    data_path = Path(
        data_dir
    ).resolve()  # resolve .. or . value:path rtype:<class 'pathlib._local.WindowsPath'>
    print(f"[DEBUG] Data path: {data_path}")
    documents = []

    # PDF files
    pdf_files = list(
        data_path.glob("**/*.pdf")  #  rtype:<class 'map'>
    )  # value:<map object at 0x000001377A13CD60> with values:<class 'pathlib._local.WindowsPath'>, rtype:<class 'list'>
    print(f"[DEBUG] Found {len(pdf_files)} PDF files: {[str(f) for f in pdf_files]}")
    if pdf_files:
        for pdf_file in pdf_files:
            print(f"[DEBUG] Loading PDF: {pdf_file}")
            try:
                loader = PyMuPDFLoader(
                    str(pdf_file)
                )  #  rtype:<class 'langchain_community.document_loaders.pdf.PyPDFLoader'>
                loaded = (
                    loader.load()
                )  #  rtype:<class 'list'> of values: langchain_core.documents.base.Document
                print(f"[DEBUG] Loaded {len(loaded)} PDF docs from {pdf_file}")
                documents.extend(loaded)
            except Exception as e:
                print(f"[ERROR] Failed to load PDF {pdf_file}: {e}")

    return documents

    # Text files

    # csv files

    # sql files
