'- PostGres Database
- pgvector extension for storing vector data in a table

psql -h localhost -p 5432 -d postgres -U postgres

CREATE TABLE embeddings (
    id bigserial PRIMARY KEY,
    content text,
    filename text,
    page_number integer,
    embedding vector( 384 ) 
);



---
claude_desktop_config.json

  "mcpServers": {    
	"weather": {
      "command": "C:\\Users\\deenayak\\.local\\bin\\uv.EXE",
      "args": [
        "--directory",
        "C:\\Users\\deenayak\\weather",
        "run",
        "weather.py"
      ]
    },
	"filesystem": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem",
        "C:/Users/deenayak/ClaudeFiles"		
      ]
    }
