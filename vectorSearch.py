import pdfplumber
from sentence_transformers import SentenceTransformer
import psycopg2
from psycopg2.extras import execute_values
import numpy as np
import os
from dotenv import load_dotenv
from datetime import datetime
from pgvector.psycopg2 import register_vector
from openai import OpenAI
from jinja2 import Template

load_dotenv()

# CHANGE: Parameterize configuration values using environment variables or function parameters
def get_openai_client(api_key, base_url):
    return OpenAI(api_key=api_key, base_url=base_url)

def get_db_connection(db_name, db_user, db_password, db_host, db_port):
    return psycopg2.connect(dbname=db_name, user=db_user, password=db_password, host=db_host, port=db_port)

def generate_embeddings(chunks, model_name):

    model = SentenceTransformer(model_name)
    for chunk in chunks:
        chunk['embedding'] = model.encode(chunk['content']).tolist()
    return chunks

def search_similar_documents(query_text, model, db_name, db_user, db_password, db_host, db_port):
    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)
    cur = conn.cursor()

    query_content = [{'content': query_text}]
    query_embedding = generate_embeddings(query_content, model)
    query_embedding_2dlist = query_embedding[0].get("embedding")
    #query_embedding_1dlist = [item for sublist in query_embedding_2dlist for item in sublist]
    
    cur.execute(f"""
        SELECT training_content.id, taxonomy_id, content, (embedding <-> '{query_embedding_2dlist}') AS vector_distance, 
            ts_rank(to_tsvector(content), phraseto_tsquery('{query_text}')) AS text_rank 
        FROM training_content JOIN taxonomy ON (taxonomy.id = training_content.taxonomy_id)
        WHERE phraseto_tsquery('{query_text}') @@ to_tsvector(content)
        ORDER BY order_index ASC, vector_distance, text_rank DESC 
        """)

    results = cur.fetchall()

    #print(results)
    
    cur.close()
    conn.close()

    return results


def query_llm_with_context(llm_client, user_query):
    
    #context_str = "".join(context_texts)
    prompt = f"User Query: {user_query}\n\nAnswer:"

    #prompt = f"Context:\n{context_str}\n\nUser Query: {user_query}\n\nAnswer:"
    
    response = llm_client.chat.completions.create(
        model=gpt_model,
        messages=[
            {"role": "system", "content": "You are a helpful assistant that answers questions based on the provided context."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content

def render_prompt(template_text, params):
    template = Template(template_text)
    return template.render(**params)

def get_content_with_prompts(db_name, db_user, db_password, db_host, db_port):
    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)

    query = """
        SELECT 
            tc.id AS content_id,
            SPLIT_PART(tc.content, ':', 4) as content,
            p.background,
            p.instruction,
            p.output_format,
            p.constraints
        FROM training_content tc
        JOIN content_prompt_link cpl 
              ON tc.id = cpl.content_id
        JOIN prompt p 
              ON p.id = cpl.prompt_id
        ORDER BY tc.id, p.id;
    """
    with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
        cur.execute(query)
        rows = cur.fetchall()

        # Convert result into structured dictionary
        result = {}
        for row in rows:
            content_id = row["content_id"]

            if content_id not in result:
                result[content_id] = row["background"] + row["instruction"] + ' Topics to include:'+ row["content"] + '. '+ row["output_format"] + row["constraints"]
            
    conn.close()
    return result

def substring_from_third(s, ch):
    positions = [i for i, c in enumerate(s) if c == ch]
    if len(positions) < 3:
        return None
    return s[positions[2]:]   

if __name__ == "__main__":
    # CHANGE: Use environment variables or input parameters for configuration
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    embedding_model = os.getenv("EMBEDDING_MODEL")
    gpt_model = os.getenv("GPT_MODEL")
    input_folder = os.getenv("INPUT_FOLDER")

    client = get_openai_client(api_key, base_url)

    search_query = input("Enter KEYWORD to search:  ")
    similar_docs = search_similar_documents(search_query, embedding_model, db_name, db_user, db_password, db_host, db_port)

    prompt_dict = get_content_with_prompts(db_name, db_user, db_password, db_host, db_port)

    i=1;

    file_path = "llm_log.txt"

    file_path = os.path.join(input_folder, 'OutputLogs', file_path)

    with open(file_path, "a", encoding="utf-8") as log_file:
        for id,taxonomy_id, content, vector_distance, text_rank in similar_docs:
            print ("----------------")

            prompt_text = prompt_dict.get(id, "not found")        
            params = {
                "content": content
            }

            #final_prompt = render_prompt(prompt_text, params)
            print(f"PROMPT {i} = {prompt_text}")

            #llm_response = query_llm_with_context(client, prompt_text)
            #print(f"LLM RESPONSE {i}: {llm_response}")

            i=i+1;
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Format the text to log
            log_entry = (
                f"TIME: {timestamp}\n"
                f"PROMPT: \n{prompt_text}\n\n"
            #    f"RESPONSE: \n{llm_response}\n"
                "--------------------------------------------------------\n\n"
            )

            # Write to log
            log_file.write(log_entry)