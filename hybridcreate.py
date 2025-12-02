import os
import json
import psycopg2
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from psycopg2.extras import execute_values
import numpy as np

load_dotenv()

def get_db_connection(db_name, db_user, db_password, db_host, db_port):
    return psycopg2.connect(dbname=db_name, user=db_user, password=db_password, host=db_host, port=db_port)

def store_embeddings(chunks, db_name, db_user, db_password, db_host, db_port):
    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)
    cur = conn.cursor()
    
    register_vector(conn)

    data_list = [(row['content'], row['taxonomy_id'], np.array(row['embedding'])) for row in chunks]
    
    execute_values(cur, "INSERT INTO training_content (content, taxonomy_id, embedding) VALUES %s", data_list)
    
    conn.commit()
    cur.close()
    conn.close()

def find_or_create_taxonomy(conn, level, name, parent_id=None):
    cur = conn.cursor()
    
    # 1. Check if the taxonomy node already exists
    cur.execute(
        """
        SELECT id FROM taxonomy 
        WHERE level = %s AND name = %s AND COALESCE(parent_id,0) = COALESCE(%s,0)
        """,
        (level, name, parent_id)
    )
    result = cur.fetchone()
    
    if result:
        taxonomy_id = result[0]
        cur.close()
        return taxonomy_id

    # 2. Create if not found
    cur.execute(
        """
        INSERT INTO taxonomy (level, name, parent_id)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (level, name, parent_id)
    )
    taxonomy_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    return taxonomy_id

def generate_embeddings(chunks, model_name):
    
    model = SentenceTransformer(model_name)
    for chunk in chunks:
        chunk['embedding'] = model.encode(chunk['content']).tolist()
    return chunks

def process_json_files(db_name, db_user, db_password, db_host, db_port,input_folder):
    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)

    for file_name in os.listdir(input_folder):
        if not file_name.endswith(".json"):
            continue

        file_path = os.path.join(input_folder, file_name)
        
        with open(file_path, "r") as f:
            data = json.load(f)

        # Validate taxonomy level
        if data.get("taxonomy_level") != "3":
            print(f"Skipping {file_name}: not a level-3 taxonomy.")
            continue

        level1 = data.get("taxonomy_name_level_1")
        level2 = data.get("taxonomy_name_level_2")
        level3 = data.get("taxonomy_name_level_3")

        content = data.get("content", "")
        
        # --- Step 1: Create or find Level 1 ---
        level1_id = find_or_create_taxonomy(conn, 1, level1, None)

        # --- Step 2: Create or find Level 2 ---
        level2_id = find_or_create_taxonomy(conn, 2, level2, level1_id)

        # --- Step 3: Create or find Level 3 ---
        level3_id = find_or_create_taxonomy(conn, 3, level3, level2_id)

        content_list = []

        chunks = content.split('. ')
        for chunk in chunks:
            if chunk.strip():
                text = level1 +" : "+level2 + " : " + level3 +" : " + chunk.strip()
                #text = chunk.strip()
                content_list.append({
                    'content': text,
                    'taxonomy_id': level3_id
                })

        chunks_with_embeddings = generate_embeddings(content_list, model_name)
        store_embeddings(chunks_with_embeddings, db_name, db_user, db_password, db_host, db_port)

        print(f"Processed {file_name}: inserted training content for taxonomy_id {level3_id}")

    conn.close()

if __name__ == "__main__":

    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    
    model_name = os.getenv("EMBEDDING_MODEL")
    input_folder = os.getenv("INPUT_FOLDER")

    input_folder = input_folder + "\\Content"

    process_json_files(db_name, db_user, db_password, db_host, db_port,input_folder)