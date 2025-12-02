import json
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def get_db_connection(db_name, db_user, db_password, db_host, db_port):
    return psycopg2.connect(dbname=db_name, user=db_user, password=db_password, host=db_host, port=db_port)


# -----------------------------------------
# INSERT OR FETCH TAXONOMY NODE
# -----------------------------------------
def get_or_create_taxonomy(conn, name, level, order_index, parent_id=None):
    cur = conn.cursor()

    # Check if already exists
    cur.execute("""
        SELECT id FROM taxonomy
        WHERE name = %s
        AND (parent_id = %s OR (parent_id IS NULL AND %s IS NULL))
    """, (name, parent_id, parent_id))

    row = cur.fetchone()

    if row:
        taxonomy_id = row[0]

        # Update order_index if different
        cur.execute("""
            UPDATE taxonomy
            SET order_index = %s
            WHERE id = %s
        """, (order_index, taxonomy_id))
        conn.commit()

        return taxonomy_id

    # Insert new record
    cur.execute("""
        INSERT INTO taxonomy (name, level, parent_id, order_index)
        VALUES (%s, %s, %s, %s)
        RETURNING id
    """, (name, level, parent_id, order_index))

    new_id = cur.fetchone()[0]
    conn.commit()
    return new_id


# -----------------------------------------
# RECURSIVE FUNCTION TO PROCESS JSON TREE
# -----------------------------------------
def process_node(conn, node, parent_id=None):
    node_id = get_or_create_taxonomy(
        conn,
        name=node["name"],
        level=node["level"],
        order_index=node.get("order_index", 1),
        parent_id=parent_id
    )

    # If children exist, process each
    if "children" in node:
        for child in node["children"]:
            process_node(conn, child, parent_id=node_id)

    return node_id


# -----------------------------------------
# MAIN PROGRAM
# -----------------------------------------
def import_taxonomy_from_json(db_name, db_user, db_password, db_host, db_port,input_folder):
    conn = get_db_connection(db_name, db_user, db_password, db_host, db_port)

    input_folder = input_folder + "\\Taxonomy"
    for file_name in os.listdir(input_folder):
        print(file_name)
        if not file_name.endswith(".json"):
            continue

        file_path = os.path.join(input_folder, file_name)
        
        with open(file_path, "r") as f:
            data = json.load(f)

        root_id = process_node(conn, data, parent_id=None)

        print(f"Import completed. Root taxonomy ID: {root_id}")
        conn.close()


# -----------------------------------------
# RUN
# -----------------------------------------
if __name__ == "__main__":

    # CHANGE: Use environment variables or input parameters for configuration
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")

    input_folder = os.getenv("INPUT_FOLDER")

    import_taxonomy_from_json(db_name, db_user, db_password, db_host, db_port,input_folder)