import pdfplumber
from sentence_transformers import SentenceTransformer
import psycopg2
from psycopg2.extras import execute_values
import numpy as np
import os
from dotenv import load_dotenv
from pgvector.psycopg2 import register_vector

load_dotenv()

# CHANGE: Parameterize configuration values using environment variables or function parameters
def get_db_connection(db_name, db_user, db_password, db_host, db_port):
    return psycopg2.connect(dbname=db_name, user=db_user, password=db_password, host=db_host, port=db_port)

def get_embedding_model(model_name):
    return SentenceTransformer(model_name)

def extract_text_from_file(file_path, taxonomy_id):
    content = []
    with open(file_path,'r') as txtfile:        
            text = txtfile.read()            
            chunks = text.split('. ')
            for chunk in chunks:
                if chunk.strip():
                    content.append({
                        'content': chunk.strip(),
                        'file_name': file_path,
                        'page_number': 1,
                        'taxonomy_id': taxonomy_id
                    })
    return content

def generate_embeddings(chunks, model_name):
    
    model = SentenceTransformer(model_name)
    for chunk in chunks:
        chunk['embedding'] = model.encode(chunk['content']).tolist()
    return chunks

def store_embeddings(chunks, db_name, db_user, db_password, db_host, db_port):
    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)
    cur = conn.cursor()
    
    register_vector(conn)

    data_list = [(row['content'], row['taxonomy_id'], row['file_name'], row['page_number'], np.array(row['embedding'])) for row in chunks]

    execute_values(cur, "INSERT INTO training_content_embeddings (content, taxonomy_id,file_name, page_number, embedding) VALUES %s", data_list)
    
    conn.commit()
    cur.close()
    conn.close()

def search_taxonomy_by_filename(db_name, db_user, db_password, db_host, db_port, filename):
    """Searches the taxonomy table for a specified file name."""

    filename_without_extension = os.path.splitext(filename)[0]

    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)
    cur = conn.cursor()
    try:
        query = "SELECT taxonomy_id FROM taxonomy WHERE taxonomy_name like %s LIMIT 1"
        cur.execute(query, (filename_without_extension,))
        results = cur.fetchone()
        return results[0]
    except Exception as e:
        print(f"Error searching taxonomy: {e}")
        return None
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":

    # CHANGE: Use environment variables or input parameters for configuration    
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    
    model_name = os.getenv("EMBEDDING_MODEL")
    input_folder = os.getenv("INPUT_FOLDER")

    for root, _, files in os.walk(input_folder):
        for file in files:
            if file.endswith('.txt'):
                taxonomy_id = search_taxonomy_by_filename (db_name, db_user, db_password, db_host, db_port, file)
                file_path = os.path.join(root, file)
                chunks = extract_text_from_file(file_path, taxonomy_id)
                chunks_with_embeddings = generate_embeddings(chunks, model_name)
                store_embeddings(chunks_with_embeddings, db_name, db_user, db_password, db_host, db_port)
                print(f"Stored {len(chunks_with_embeddings)} embeddings in the database.")
    