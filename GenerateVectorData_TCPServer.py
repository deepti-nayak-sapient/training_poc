 # Code generated via "Slingshot" 
import pdfplumber
from sentence_transformers import SentenceTransformer
import psycopg2
from psycopg2.extras import execute_values
import numpy as np
import os
from dotenv import load_dotenv
from pgvector.psycopg2 import register_vector
import socket

load_dotenv()

def get_db_connection(db_name, db_user, db_password, db_host, db_port):
    return psycopg2.connect(dbname=db_name, user=db_user, password=db_password, host=db_host, port=db_port)

def get_embedding_model(model_name):
    return SentenceTransformer(model_name)

def extract_text_from_pdf(pdf_path):
    content = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                chunks = text.split('. ')
                for chunk in chunks:
                    if chunk.strip():
                        content.append({
                            'content': chunk.strip(),
                            'filename': pdf_path,
                            'page_number': i + 1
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

    data_list = [(row['content'], row['filename'], row['page_number'], np.array(row['embedding'])) for row in chunks]

    execute_values(cur, "INSERT INTO embeddings (content, filename, page_number, embedding) VALUES %s", data_list)
    
    conn.commit()
    cur.close()
    conn.close()

def handle_client_connection(client_socket, model_name, db_name, db_user, db_password, db_host, db_port):
    try:
        request = client_socket.recv(1024).decode()
        print(f"Received request: {request}")

        # Assuming the request contains the path to a PDF file
        input_folder = request.strip()
        for root, _, files in os.walk(input_folder):
            for file in files:
                pdf_path = os.path.join(root, file)
                
                if os.path.exists(pdf_path) and pdf_path.endswith('.pdf'):
                    chunks = extract_text_from_pdf(pdf_path)
                    chunks_with_embeddings = generate_embeddings(chunks, model_name)
                    store_embeddings(chunks_with_embeddings, db_name, db_user, db_password, db_host, db_port)
                    response = f"Stored {len(chunks_with_embeddings)} embeddings in the database."
                else:
                    response = "Invalid file path or file type."

        client_socket.send(response.encode())
    except Exception as e:
        client_socket.send(f"Error: {str(e)}".encode())
    finally:
        client_socket.close()

if __name__ == "__main__":
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    model_name = os.getenv("EMBEDDING_MODEL")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('0.0.0.0', 9999))
    server.listen(5)
    print("Server listening on port 9999")

    while True:
        client_sock, addr = server.accept()
        print(f"Accepted connection from {addr}")
        handle_client_connection(client_sock, model_name, db_name, db_user, db_password, db_host, db_port)