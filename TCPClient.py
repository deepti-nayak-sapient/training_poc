 # Code generated via "Slingshot" 
import socket

def tcp_client(server_ip, server_port, file_path):
    # Create a socket object
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        # Connect to the server
        client_socket.connect((server_ip, server_port))
        
        # Send the file path to the server
        client_socket.send(file_path.encode())
        
        # Receive the response from the server
        response = client_socket.recv(4096).decode()
        print(f"Server response: {response}")
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        # Close the connection
        client_socket.close()

if __name__ == "__main__":
    # Define server IP, port, and the file path to send
    SERVER_IP = '127.0.0.1'
    SERVER_PORT = 9999
    FILE_PATH = 'C:\\Users\\deenayak\\PDF_Files'  # Update this path to your PDF file

    # Run the TCP client
    tcp_client(SERVER_IP, SERVER_PORT, FILE_PATH)