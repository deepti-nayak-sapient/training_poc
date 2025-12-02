import pdfplumber
from sentence_transformers import SentenceTransformer
import psycopg2
from psycopg2.extras import execute_values
import numpy as np
import os

# Load embedding model (e.g., all-MiniLM-L6-v2 which has 384 dimensions)
# Or use OpenAIEmbeddings (1536 dimensions)
model = SentenceTransformer('all-MiniLM-L6-v2')
EMBEDDING_DIM = 768 # Adjust dimension size in SQL table accordingly

DB_NAME = "postgres"
DB_USER = "postgres"
DB_PASSWORD = "admin"
DB_HOST = "localhost"
DB_PORT = "5432"

def extract_text_from_pdf(pdf_path):
    content = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                # Basic chunking by splitting into sentences or fixed size (consider a more advanced method for production)
                chunks = text.split('. ')
                for chunk in chunks:
                    if chunk.strip():
                        content.append({
                            'content': chunk.strip(),
                            'filename': pdf_path,
                            'page_number': i + 1
                        })
    return content

def generate_embeddings(chunks):
    for chunk in chunks:        
        chunk['embedding'] = model.encode(chunk['content']).tolist()
    return chunks


def store_embeddings(chunks):
    conn = psycopg2.connect(dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT)
    cur = conn.cursor()
    
    # Register the vector type with psycopg2
    from pgvector.psycopg2 import register_vector
    register_vector(conn)

    # Prepare data for batch insertion
    data_list = [(row['content'], row['filename'], row['page_number'], np.array(row['embedding'])) for row in chunks]

    # Use execute_values for batch insertion
    execute_values(cur, "INSERT INTO embeddings (content, filename, page_number, embedding) VALUES %s", data_list)
    
    conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":

    input_folder = "C:\\Users\\deenayak\\ClaudeFiles"

    for root, _, files in os.walk(input_folder):
        for file in files:
            if file.endswith('.pdf'):
                pdf_path = os.path.join(root, file)

                print(pdf_path)

                chunks = extract_text_from_pdf(pdf_path)
                chunks_with_embeddings = generate_embeddings(chunks)
                store_embeddings(chunks_with_embeddings)

                print(f"Stored {len(chunks_with_embeddings)} embeddings in the database.")
def search_similar_documents(query_text, top_k=5):
    conn = psycopg2.connect(dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT)
    cur = conn.cursor()

    query_content=[]

    query_content.append({'content': query_text.split()})

    query_embedding = generate_embeddings(query_content)

    query_embedding_2dlist = query_embedding[0].get("embedding")

    query_embedding_1dlist = [item for sublist in query_embedding_2dlist for item in sublist]

    cur.execute(f"SELECT content, embedding <-> '{query_embedding_1dlist}' AS distance FROM embeddings ORDER BY distance LIMIT 10")
    results = cur.fetchall()

    return results

    cur.close()
    conn.close();

if __name__ == "__main__":

    input_folder = "C:\\Users\\deenayak\\ClaudeFiles"

    #for root, _, files in os.walk(input_folder):
    #    for file in files:
    #        if file.endswith('.pdf'):
    #            pdf_path = os.path.join(root, file)

    #            print(pdf_path)

    #            chunks = extract_text_from_pdf(pdf_path)
    #            chunks_with_embeddings = generate_embeddings(chunks)
    #            store_embeddings(chunks_with_embeddings)

    #            print(f"Stored {len(chunks_with_embeddings)} embeddings in the database.")
    
    search_query = "Curve"
    similar_docs = search_similar_documents(search_query)

    for doc_content, distance in similar_docs:
        print(f"Content: {doc_content}, Cosine Distance: {distance}")

                