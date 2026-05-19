import os
from langchain_community.document_loaders import DirectoryLoader, UnstructuredMarkdownLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter # 1. Import Splitter

# 1. Konfigurasi model embedding
print("Memuat model embedding...")
model_name = "sentence-transformers/all-MiniLM-L6-v2"
embedding_model = HuggingFaceEmbeddings(model_name=model_name)

# 2. Loading Data
print("Memproses dokumen D&D...")
data_path = './data'
loader = DirectoryLoader(data_path, glob="**/*.md", loader_cls=UnstructuredMarkdownLoader)

documents = []
try:
    documents = loader.load()
    print(f"Berhasil memuat {len(documents)} file mentah.")
    
    # 2. Proses Splitting (Pemotongan Teks)
    # chunk_size: jumlah karakter per potongan
    # chunk_overlap: jumlah karakter yang "overlap" agar konteks tidak terputus
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)
    all_splits = text_splitter.split_documents(documents)
    print(f"Teks telah dipecah menjadi {len(all_splits)} potongan kecil.")
    
except Exception as e:
    print(f"Gagal memuat dokumen: {e}")

# 3. Vektorisasi dan Simpan ke ChromaDB
if os.path.exists("./db"):
    # Jika folder ada, kita muat
    print("Database ditemukan. Memuat database...")
    vector_db = Chroma(
        persist_directory="./db", 
        embedding_function=embedding_model,
        collection_metadata={"hnsw:space": "cosine"}
    )
    # TIPS: Cek apakah database benar-benar ada isinya
    count = vector_db._collection.count()
    print(f"Jumlah dokumen dalam database: {count}")
    
    if count == 0 and len(all_splits) > 0:
        print("Database kosong! Mengisi ulang data...")
        vector_db.add_documents(all_splits)
else:
    # Jika folder tidak ada, buat baru
    print("Membuat database baru dengan Cosine Similarity...")
    vector_db = Chroma.from_documents(
        documents=all_splits, 
        embedding=embedding_model, 
        persist_directory="./db",
        collection_metadata={"hnsw:space": "cosine"}
    )
    print("Proses simpan selesai.")
# 4. Uji Coba Pencarian
if vector_db:
    query = "What is the stat of a goblin"
    results = vector_db.similarity_search(query, k=3)
    print("\nHasil pencarian (3 potongan teratas):")
    for i, doc in enumerate(results):
        print(f"\n--- Potongan {i+1} ---")
        print(doc.page_content)